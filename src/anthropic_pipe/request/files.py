"""Compiled Pipe method group: file handling (native PDF documents, Anthropic Files API upload, Skills validation, code_execution file download). Compiled into class Pipe."""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class PipeRequestFilesMethods:
    async def _may_read_file(self, record: Any, user: Optional[dict]) -> bool:
        """OpenWebUI's own rule for reading a file: owner, admin, or shared with the user.

        File ids come from the client, and OpenWebUI checks them only where it
        reads a file itself (retrieval/utils.py), not before the pipe. Without
        its check, or without a known user, only the owner may read.
        """
        user_id = (user or {}).get("id")
        if not user_id:
            return False
        if record.user_id == user_id:
            return True
        try:
            from open_webui.utils.access_control.files import has_access_to_file

            return user.get("role") == "admin" or bool(
                await has_access_to_file(record.id, "read", self._owui_user(user))
            )
        except Exception as e:
            logger.warning(f"Access to file {record.id} could not be checked, only its owner may read it: {e}")
            return False

    async def _load_file(self, file_id: str, user: Optional[dict]) -> Any:
        """The file's record, or None if it does not exist or ``user`` may not read it."""
        record = await Files.get_file_by_id(file_id)
        if record and not await self._may_read_file(record, user):
            logger.warning(f"File {file_id} refused: the user may not read it")
            return None
        return record

    async def _drop_unreadable_files(
        self,
        files: Optional[List[Dict[str, Any]]],
        markers: List[str],
        user: Optional[dict],
        status: Any,
        told: set,
    ) -> tuple[List[Dict[str, Any]], List[str]]:
        """``files`` and ``markers`` without the files ``user`` may not read, telling the user once per file.

        Only for the message: every place that reads a file checks again (_load_file).
        """

        async def readable(file_id: Any, name: str) -> bool:
            """False for an existing file the user may not read."""
            if not FILES_AVAILABLE or not isinstance(file_id, str) or not file_id:
                return True
            if file_id in told:
                return False
            try:
                record = await Files.get_file_by_id(file_id)
            except Exception:
                return True  # nothing can be read then either
            if not record or await self._may_read_file(record, user):
                return True
            told.add(file_id)
            logger.warning(f"File {file_id} refused: the user may not read it")
            await status.notification(
                f"{name or 'A file'} was not sent to Claude: you do not have access to it.", type="warning"
            )
            return False

        kept_files = [
            f for f in files or [] if f.get("type") != "file" or await readable(f.get("id"), f.get("name", ""))
        ]
        kept_markers = []
        for entry in markers:
            parts = entry.split(":", 2)
            if len(parts) == 3 and parts[1] in ("pdf", "fctx", "upload"):
                file_id, _, name = unquote(parts[2]).partition(":")
                if not await readable(file_id, name):
                    continue
            kept_markers.append(entry)
        return kept_files, kept_markers

    async def _get_pdf_base64_from_file_id(
        self, file_id: str, user: Optional[dict] = None
    ) -> Optional[tuple[str, str]]:
        """
        Read a PDF file from storage and return base64 encoded data.

        Args:
            file_id: The OpenWebUI file ID
            user: The requesting user (``__user__``), who must be allowed to read it

        Returns:
            tuple[str, str]: (base64_data, filename) or None if not available
        """
        if not FILES_AVAILABLE:
            logger.warning("Files/Storage modules not available for PDF native upload")
            return None

        try:
            file = await self._load_file(file_id, user)
            if not file:
                logger.warning(f"File not found: {file_id}")
                return None

            # Check if it's a PDF
            content_type = file.meta.get("content_type", "")
            filename = file.meta.get("name", file.filename)

            if content_type != "application/pdf" and not filename.lower().endswith(
                ".pdf"
            ):
                logger.debug(f"File {file_id} is not a PDF: {content_type}")
                return None

            # Get file path from storage
            file_path = Storage.get_file(file.path)
            file_path = Path(file_path)

            if not file_path.is_file():
                logger.warning(f"PDF file not found on disk: {file_id}")
                return None

            # Request size limit: 128 MB on the first-party Claude API since
            # 2026-10-28, 20-32 MB on proxies and partner platforms. base64 adds
            # a third and the rest of the conversation shares the request.
            # ponytail: per-file cap only; several large PDFs in one chat can
            # still add up past the limit (API answers 413).
            if self.valves.ANTHROPIC_BASE_URL.rstrip("/") == self._DEFAULT_API_BASE:
                max_pdf_size = 64 * 1024 * 1024
            else:
                max_pdf_size = 25 * 1024 * 1024
            pdf_size = file_path.stat().st_size
            if pdf_size > max_pdf_size:
                logger.warning(f"PDF too large for native upload: {pdf_size} bytes")
                return None

            with open(file_path, "rb") as pdf_file:
                pdf_data = pdf_file.read()
                encoded_data = base64.b64encode(pdf_data).decode("utf-8")

            logger.debug(
                f"Successfully encoded PDF: {file_id} ({len(pdf_data)} bytes)"
            )
            return (encoded_data, filename)

        except Exception as e:
            logger.error(f"Error reading PDF file {file_id}: {e}")
            return None

    @staticmethod
    def _collect_file_ids(value: Any) -> List[str]:
        """Recursively collect file/id-like identifiers from a nested dict/list structure."""
        ids: List[str] = []
        if isinstance(value, dict):
            for key in ("id", "file_id"):
                file_id_value = value.get(key)
                if isinstance(file_id_value, str) and file_id_value:
                    ids.append(file_id_value)
            for key in ("file", "meta", "metadata"):
                nested = value.get(key)
                if nested is not None:
                    ids.extend(Pipe._collect_file_ids(nested))
        elif isinstance(value, list):
            for item in value:
                ids.extend(Pipe._collect_file_ids(item))
        return ids

    @staticmethod
    def _written_user_messages(processed_messages: List[Dict[str, Any]]) -> List[tuple[int, int]]:
        """(index among the user-role messages, position in the list) of every message the user wrote.

        OpenWebUI 0.13 puts hidden tool results (skill list, memories, attached
        knowledge) after the question; they arrive as a user message of
        tool_result blocks and are left out here. The index still counts them,
        so anchors stored by earlier versions keep pointing at the same message.
        """
        written: List[tuple[int, int]] = []
        index = -1
        for position, m in enumerate(processed_messages):
            if m.get("role") != "user":
                continue
            index += 1
            content = m.get("content")
            only_tool_results = (
                isinstance(content, list)
                and bool(content)
                and all(isinstance(b, dict) and b.get("type") == "tool_result" for b in content)
            )
            if not only_tool_results:
                written.append((index, position))
        return written

    @classmethod
    def _resolve_full_context_anchors(
        cls,
        marker_kind: str,
        accept,
        __files__: Optional[List[Dict[str, Any]]],
        previous_marker_metadata: List[str],
        processed_messages: List[Dict[str, Any]],
        raw_messages: Optional[List[Dict[str, Any]]] = None,
        include=None,
        legacy_idx: Optional[Dict[str, int]] = None,
    ) -> tuple[Dict[str, int], Dict[str, str]]:
        """Decide which user message each full-context file belongs to.

        Shared by the native-PDF path and the plain-text path: both must pin a
        file to the message it was attached to, because a block that moves to
        the newest message every turn rewrites the cache prefix every turn.

        Anchor priority per file:
          1) a marker persisted by an earlier pipe turn,
          2) ownership in OpenWebUI's raw ``message.files``,
          3) ``legacy_idx``, the index older versions stored for Files API
             uploads; it could name a tool result, then the message before it,
          4) the latest user message, for genuinely new uploads.

        Files known only from prior markers are re-included, because OpenWebUI
        does not reliably re-send full-context files in ``__files__`` on
        follow-up turns; dropping them would make the block vanish mid-history.

        ``accept`` filters by filename (PDF vs. everything else). ``include``
        picks the files of ``__files__`` that qualify at all (default: those
        the user attached with ``context == "full"``). Returns
        ``(file_id -> anchor_msg_idx, file_id -> filename)``, both ordered by
        (anchor, file_id) so the rendered block order cannot drift between turns
        just because the underlying dicts were populated from different sources.
        """
        prior_msg_idx: Dict[str, int] = {}
        prior_filename: Dict[str, str] = {}
        for entry in previous_marker_metadata or []:
            parts = entry.split(":", 2)
            if len(parts) < 3 or parts[1] != marker_kind:
                continue
            try:
                msg_idx = int(parts[0])
            except ValueError:
                continue
            decoded = unquote(parts[2])
            file_id_part, _, fname_part = decoded.partition(":")
            if file_id_part:
                prior_msg_idx[file_id_part] = msg_idx
                if fname_part:
                    prior_filename[file_id_part] = fname_part

        # The latest message the user wrote: a file does not belong to a tool result.
        written_msg_idx = [index for index, _ in cls._written_user_messages(processed_messages)]
        latest_user_msg_idx = written_msg_idx[-1] if written_msg_idx else 0

        raw_file_msg_idx: Dict[str, int] = {}
        if raw_messages:
            raw_user_msg_idx = -1
            for raw_msg in raw_messages:
                if not isinstance(raw_msg, dict) or raw_msg.get("role") != "user":
                    continue
                raw_user_msg_idx += 1
                for file_id in cls._collect_file_ids(raw_msg.get("files")):
                    # raw_messages keep tool results apart (role "tool")
                    if raw_user_msg_idx < len(written_msg_idx):
                        raw_file_msg_idx.setdefault(file_id, written_msg_idx[raw_user_msg_idx])
        for file_id, stored_idx in (legacy_idx or {}).items():
            before = [i for i in written_msg_idx if i <= stored_idx]
            raw_file_msg_idx.setdefault(file_id, before[-1] if before else latest_user_msg_idx)

        anchor: Dict[str, int] = {}
        filename: Dict[str, str] = {}

        for file in __files__ or []:
            if file.get("type") != "file" or not (
                include(file) if include else file.get("context") == "full"
            ):
                continue
            file_id = file.get("id")
            if not file_id:
                continue
            file_name = file.get("name", "")
            if not accept(file_name):
                continue
            anchor[file_id] = prior_msg_idx.get(
                file_id, raw_file_msg_idx.get(file_id, latest_user_msg_idx)
            )
            filename[file_id] = file_name

        for file_id, msg_idx in prior_msg_idx.items():
            if file_id in anchor:
                continue
            anchor[file_id] = msg_idx
            if file_id in prior_filename:
                filename[file_id] = prior_filename[file_id]

        ordered = sorted(anchor.items(), key=lambda kv: (kv[1], kv[0]))
        return (
            {fid: idx for fid, idx in ordered},
            {fid: filename[fid] for fid, _ in ordered if fid in filename},
        )

    async def _get_file_text_from_file_id(self, file_id: str, user: Optional[dict] = None) -> Optional[str]:
        """Return the plain text OpenWebUI extracted for a file, or None.

        This is the same content OpenWebUI itself injects into its ``<context>``
        template for a full-context file, so reading it here changes what the
        model sees only in position, not in substance -- and it keeps working on
        later turns, when the file is gone from ``__files__``.
        """
        if not FILES_AVAILABLE:
            return None
        try:
            file = await self._load_file(file_id, user)
        except Exception as e:
            logger.warning(f"Full-context text: could not load file {file_id}: {e}")
            return None
        if not file:
            return None
        data = getattr(file, "data", None)
        content = data.get("content") if isinstance(data, dict) else None
        if isinstance(content, str) and content.strip():
            return content.strip()
        return None

    @staticmethod
    async def _owui_always_full_context() -> bool:
        """OpenWebUI's admin switch "Always use full context" (rag.full_context)."""
        try:
            from open_webui.models.config import Config

            return bool(await Config.get("rag.full_context"))
        except Exception:
            return False

    async def _full_text_file_ids(
        self, __files__: Optional[List[Dict[str, Any]]], __metadata__: Optional[dict], user: Optional[dict] = None
    ) -> set:
        """Files whose whole extracted text OpenWebUI puts into the prompt.

        Either the user chose Full Context, the admin switch "Always use full
        context" is on, or the text is under OpenWebUI's full-text threshold
        (rag.full_context_char_threshold). The threshold is not recomputed here:
        ``__metadata__["sources"]`` holds what OpenWebUI actually injected, and a
        whole-file source is one document equal to the file's stored text, where
        retrieval yields chunks.

        The admin switch leaves ``context`` unset in the frontend (the toggle is
        hidden) and sends every chunk of a large file, so the stored text is the
        same content in one cacheable block. It never makes a PDF native: that
        stays the user's click, as in the UI.
        """
        always = await self._owui_always_full_context()
        ids = {
            f["id"]
            for f in __files__ or []
            if f.get("type") == "file"
            and f.get("id")
            and (f.get("context") == "full" or (always and not f.get("collection_name") and not f.get("docs")))
        }
        for source in (__metadata__ or {}).get("sources") or []:
            if not isinstance(source, dict):
                continue
            item = source.get("source") or {}
            file_id = item.get("id")
            docs = source.get("document") or []
            if item.get("type") != "file" or not file_id or file_id in ids or len(docs) != 1:
                continue
            text = await self._get_file_text_from_file_id(file_id, user)
            if text and isinstance(docs[0], str) and docs[0].strip() == text:
                ids.add(file_id)
        return ids

    @staticmethod
    def _native_pdf_ids(
        __files__: Optional[List[Dict[str, Any]]],
        previous_marker_metadata: Optional[List[str]] = None,
    ) -> Dict[str, str]:
        """PDFs sent to Claude as native documents this turn: file_id -> filename.

        Those attached with "Use Full Document" (``context == "full"``). A file
        keeps the form its first marker gave it (``pdf`` or ``fctx``), so
        switching USE_PDF_NATIVE_UPLOAD mid-chat neither sends it twice nor
        rewrites the cached prefix.
        """
        prior: Dict[str, tuple] = {}
        for entry in previous_marker_metadata or []:
            parts = entry.split(":", 2)
            if len(parts) < 3 or parts[1] not in ("pdf", "fctx"):
                continue
            file_id, _, name = unquote(parts[2]).partition(":")
            if file_id:
                prior.setdefault(file_id, (parts[1], name))

        native = {fid: name for fid, (kind, name) in prior.items() if kind == "pdf"}
        for f in __files__ or []:
            file_id = f.get("id")
            name = f.get("name", "")
            if (
                f.get("type") == "file"
                and file_id
                and file_id not in prior
                and f.get("context") == "full"
                and name.lower().endswith(".pdf")
                and not f.get("collection_name")
                and not f.get("docs")
            ):
                native[file_id] = name
        return native

    async def _get_full_context_texts(
        self,
        __files__: Optional[List[Dict[str, Any]]],
        previous_marker_metadata: List[str],
        processed_messages: List[Dict[str, Any]],
        raw_messages: Optional[List[Dict[str, Any]]] = None,
        exclude_pdfs: bool = True,
        full_text_ids: Optional[set] = None,
        native_pdf_ids: Optional[set] = None,
        user: Optional[dict] = None,
    ) -> tuple[Dict[int, List[Dict[str, Any]]], List[str], List[str]]:
        """Turn non-native full-context uploads into anchored, cacheable text blocks.

        A file uploaded with Full Context arrives inside OpenWebUI's
        ``### Task: ... <context><source>...`` template, merged into the last
        user message. The cache-control pass has to treat that template as
        volatile -- for retrieved RAG chunks it genuinely is, they are re-ranked
        against every new question -- so the breakpoint lands *before* it and the
        file is re-sent uncached on every single turn. For a 2 MB EPUB that is
        the whole book, every turn.

        A full-context file is not volatile, though: it is the entire file, the
        same bytes each turn. So it gets the same treatment PDFs already get --
        anchored to the user message it was attached to, placed ahead of the
        prose, and cut out of the RAG template by the caller. From there the
        existing breakpoint covers it and the book is written to cache once.

        Returns ``(anchor_msg_idx -> blocks, markers, filenames)``; the filenames
        are what the caller must strip from the RAG template.
        """
        blocks_by_user_msg: Dict[int, List[Dict[str, Any]]] = {}
        markers: List[str] = []
        filenames: List[str] = []

        if not FILES_AVAILABLE:
            return blocks_by_user_msg, markers, filenames

        include = None
        if full_text_ids is not None:
            # Whole files OpenWebUI injects: chosen by the user or under its
            # full-text threshold. Native PDFs are sent as documents instead.
            include = lambda f: f.get("id") in full_text_ids and f.get("id") not in (native_pdf_ids or ())
        anchors, names = self._resolve_full_context_anchors(
            "fctx",
            lambda name: not (exclude_pdfs and name.lower().endswith(".pdf")),
            __files__,
            previous_marker_metadata,
            processed_messages,
            raw_messages,
            include=include,
        )

        for file_id, anchor_msg_idx in anchors.items():
            content = await self._get_file_text_from_file_id(file_id, user)
            if not content:
                continue
            title = names.get(file_id) or file_id
            blocks_by_user_msg.setdefault(anchor_msg_idx, []).append(
                {
                    "type": "text",
                    "text": f'<source name="{title}">\n{content}\n</source>',
                }
            )
            filenames.append(title)
            markers.append(
                self._create_metadata_marker(
                    "fctx", f"{file_id}:{title}", messagenum=anchor_msg_idx
                )
            )

        if filenames:
            logger.debug(
                f"📎 Full-context text: anchored {len(filenames)} file(s) as cacheable blocks"
            )
        return blocks_by_user_msg, markers, filenames

    async def _get_full_context_pdfs(
        self,
        __files__: Optional[List[Dict[str, Any]]],
        previous_marker_metadata: List[str],
        processed_messages: List[Dict[str, Any]],
        raw_messages: Optional[List[Dict[str, Any]]] = None,
        native_pdf_ids: Optional[set] = None,
        user: Optional[dict] = None,
    ) -> tuple[Dict[int, List[Dict[str, Any]]], List[str]]:
        """
        Extract PDFs from __files__ that should be uploaded as native documents.

        Each PDF is anchored to the user-message it was first attached to so that
        the byte-prefix of the conversation stays cache-stable across turns. New
        PDFs are anchored to the most recent user message; PDFs that were already
        anchored on previous turns are restored at the same anchor index by
        re-loading the base64 from disk.

        Args:
            __files__: List of file objects from OpenWebUI (current turn).
            previous_marker_metadata: Marker entries extracted from the prior
                assistant message. Each entry is "msg_idx:id:url_encoded_value".
            processed_messages: Full message list — used to count user messages
                and decide where to anchor new PDFs.
            raw_messages: Original OpenWebUI messages. Historical user messages
                can carry a `files` list, which is the most reliable source for
                restoring the original PDF attachment turn when OpenWebUI keeps
                passing old full-context files in `__files__`.

        Returns:
            tuple:
              - dict[int, list[dict]] mapping user_msg_index → list of document
                blocks to prepend to that message's content.
              - list of metadata markers (already formatted strings) that should
                be appended to the next assistant text response.
        """
        blocks_by_user_msg: Dict[int, List[Dict[str, Any]]] = {}
        markers: List[str] = []

        if not FILES_AVAILABLE:
            return blocks_by_user_msg, markers

        pdf_anchor, pdf_filename = self._resolve_full_context_anchors(
            "pdf",
            lambda name: name.lower().endswith(".pdf"),
            __files__,
            previous_marker_metadata,
            processed_messages,
            raw_messages,
            include=None if native_pdf_ids is None else (lambda f: f.get("id") in native_pdf_ids),
        )

        for file_id, anchor_msg_idx in pdf_anchor.items():
            # Re-load base64 every turn (Anthropic native PDF blocks have no
            # file-id reuse; the bytes must be present for the cache prefix to
            # remain stable)
            result = await self._get_pdf_base64_from_file_id(file_id, user)
            if not result:
                continue
            encoded_data, filename = result
            title = pdf_filename.get(file_id) or filename

            blocks_by_user_msg.setdefault(anchor_msg_idx, []).append(
                {
                    "type": "document",
                    "source": {
                        "type": "base64",
                        "media_type": "application/pdf",
                        "data": encoded_data,
                    },
                    "title": title,
                }
            )
            markers.append(
                self._create_metadata_marker(
                    "pdf", f"{file_id}:{title}", messagenum=anchor_msg_idx
                )
            )

        return blocks_by_user_msg, markers

    async def _save_output_file(
        self,
        file_id: str,
        api_key: str,
        user_id: str,
    ) -> Optional[Dict[str, Any]]:
        """Copy a file Claude made from the Files API to OpenWebUI; its entry for a message's file list."""
        try:
            import hashlib
            import io
            import uuid

            client = self._build_anthropic_client(api_key)

            # Get file metadata first
            file_meta = await client.beta.files.retrieve_metadata(file_id=file_id)
            filename = getattr(file_meta, "filename", file_id) or file_id

            # Download file content (async binary response — .read() is a coroutine)
            response = await client.beta.files.download(file_id=file_id)
            content = await response.read()

            # Save to OpenWebUI storage. upload_file(file: BinaryIO, filename, tags)
            # returns a (contents, file_path) tuple; tags is required.
            owui_file_id = str(uuid.uuid4())
            storage_filename = f"code_exec_{owui_file_id}_{filename}"
            _, file_path = Storage.upload_file(io.BytesIO(content), storage_filename, {})

            mime = getattr(file_meta, "mime_type", None) or "application/octet-stream"
            # OpenWebUI's preview shows the stored text of text files.
            is_text = mime.startswith("text/") or mime == "application/json"
            data = {"content": content.decode("utf-8", "replace").replace("\x00", "")} if is_text else {}

            # Create OpenWebUI file record
            file_hash = hashlib.sha256(content).hexdigest()
            await Files.insert_new_file(
                user_id=user_id,
                form_data=type("FileForm", (), {
                    "model_dump": lambda self_: {
                        "id": owui_file_id,
                        "hash": file_hash,
                        "filename": filename,
                        "path": file_path,
                        "data": data,
                        "meta": {
                            "content_type": mime,
                            "size": len(content),
                            "source": "anthropic_code_execution",
                            "anthropic_file_id": file_id,
                        },
                    }
                })(),
            )

            is_image = mime.startswith("image/")
            return {
                "type": "image" if is_image else "file",
                "id": owui_file_id,
                "url": f"/api/v1/files/{owui_file_id}/content" if is_image else owui_file_id,
                "name": filename,
                "size": len(content),
                "content_type": mime,
            }

        except Exception as e:
            logger.error(f"Failed to download file {file_id}: {e}")
            return None

    @staticmethod
    def _insert_file_blocks(
        processed_messages: List[Dict[str, Any]], blocks_by_user_msg: Dict[int, List[Dict[str, Any]]]
    ) -> None:
        """Put each block list at the start of its user message, after any tool results (the API wants those first)."""
        user_messages = [m for m in processed_messages if m["role"] == "user"]
        for index, blocks in blocks_by_user_msg.items():
            if index >= len(user_messages):
                continue
            msg = user_messages[index]
            content = msg["content"]
            if isinstance(content, str):
                content = [{"type": "text", "text": content}]
            at = 0
            while at < len(content) and content[at].get("type") == "tool_result":
                at += 1
            msg["content"] = content[:at] + blocks + content[at:]

    def _effective_api_key(self, user: Optional[dict]) -> str:
        """The key this user's requests go out with: their own, else the admin's (may be encrypted)."""
        own = getattr((user or {}).get("valves"), "ANTHROPIC_API_KEY", "") or ""
        return own.strip() or self.valves.ANTHROPIC_API_KEY

    def _api_key_scope(self, api_key: str) -> str:
        """Short one-way fingerprint of key, endpoint and workspace.

        Anthropic's files and containers exist only in the key's workspace.
        """
        import hashlib

        parts = (
            decrypt_valve_secret(api_key).strip(),
            self.valves.ANTHROPIC_BASE_URL.strip().rstrip("/") or self._DEFAULT_API_BASE,
            (self.valves.ANTHROPIC_WORKSPACE_ID or "").strip(),
        )
        return hashlib.sha256("\n".join(parts).encode()).hexdigest()[:16]

    async def _process_files_api_data(
        self,
        __files__: Optional[List[Dict[str, Any]]],
        __event_emitter__: Callable[[Dict[str, Any]], Awaitable[None]],
        processed_messages: List[Dict[str, Any]],
        previous_marker_metadata: Optional[List[str]] = None,
        raw_messages: Optional[List[Dict[str, Any]]] = None,
        user: Optional[dict] = None,
        container_since: Optional[int] = None,
    ) -> tuple[Dict[int, List[Dict[str, Any]]], List[str], Dict[str, str]]:
        """Upload the attached files to Anthropic's Files API for code execution.

        Every attached file counts, with or without Use Full Document; images
        go through vision and knowledge collections stay with OpenWebUI. The
        OpenWebUI file's metadata caches one Anthropic file id per key scope;
        an ``anthropic_file_id`` of older versions does not say which key it
        belongs to, so such a file is uploaded once more. A marker
        pins each file to the message it was attached to, like the PDFs and
        texts above.

        A new container only mounts the uploads of the newest message (measured
        2026-12-23), so a file the current container lacks is also put there.
        That copy stays in its message on later turns, with a marker of its own:
        taking it out again would rewrite the cached prefix and invalidate the
        thinking signed behind it. Chats in which Claude never runs code gain
        one small block per file and turn.

        ``container_since``: how many messages the request had that created the
        container this one reuses (the number in the first marker of that
        container); None if there is no usable container.

        Returns ``(anchor_msg_idx -> container_upload blocks, markers,
        file_id -> filename)``. A file that is not in the last one was not
        uploaded; the user has been told.
        """
        blocks_by_user_msg: Dict[int, List[Dict[str, Any]]] = {}
        markers: List[str] = []
        uploaded: Dict[str, str] = {}
        status = StatusEmitter(__event_emitter__)

        api_key = self._effective_api_key(user)
        scope = self._api_key_scope(api_key)

        async def failed(name: str, reason: str) -> None:
            """Tell the user that a file did not reach Claude's container."""
            # An HTTP library may quote a header it rejects.
            reason = reason.replace(decrypt_valve_secret(api_key).strip() or "\0", "[API key]")
            logger.error(f"Files API upload of {name} failed: {reason}")
            await status.notification(f"{name} could not be uploaded to Anthropic: {reason[:200]}", type="warning")

        import io

        records: Dict[str, Any] = {}
        legacy_idx: Dict[str, int] = {}
        for file in __files__ or []:
            file_id = file.get("id")
            # A plain upload may name its own collection, file-<id>.
            if (
                file.get("type") != "file"
                or not file_id
                or file.get("docs")
                or file.get("collection_name") not in (None, "", f"file-{file_id}")
            ):
                continue
            record = await self._load_file(file_id, user)
            meta = (record.meta if record else None) or {}
            content_type = file.get("content_type") or meta.get("content_type") or ""
            if content_type.startswith("image/"):
                continue
            records[file_id] = record
            if isinstance(meta.get("anthropic_file_msg_idx"), int):
                legacy_idx[file_id] = meta["anthropic_file_msg_idx"]

        anchors, names = self._resolve_full_context_anchors(
            "upload",
            lambda name: True,
            __files__,
            previous_marker_metadata or [],
            processed_messages,
            raw_messages,
            include=lambda f: f.get("id") in records,
            legacy_idx=legacy_idx,
        )
        client = self._build_anthropic_client(api_key)

        pinned: Dict[str, set] = {}
        for entry in previous_marker_metadata or []:
            parts = entry.split(":", 2)
            if len(parts) == 3 and parts[1] == "upload" and parts[0].isdigit():
                pinned.setdefault(unquote(parts[2]).partition(":")[0], set()).add(int(parts[0]))
        written = self._written_user_messages(processed_messages)
        newest = written[-1][0] if written else 0
        # The container holds what the message it was created for, or a later one, brought along.
        mounted_from = None
        if container_since is not None:
            mounted_from = max((index for index, position in written if position < container_since), default=0)

        for file_id in sorted(anchors):
            record = records[file_id] if file_id in records else await self._load_file(file_id, user)
            name = names.get(file_id) or getattr(record, "filename", None) or file_id
            if not record:
                await failed(name, "the file no longer exists or you do not have access to it.")
                continue
            cached = (record.meta or {}).get("anthropic_file_ids")
            cached = cached if isinstance(cached, dict) else {}
            anthropic_file_id = cached.get(scope)
            if not anthropic_file_id:
                try:
                    file_path = Storage.get_file(record.path)
                    if not file_path or not Path(file_path).is_file():
                        await failed(name, "the file is missing in Open WebUI's storage.")
                        continue
                    with open(file_path, "rb") as f:
                        file_content = f.read()
                    await status.activity(f"☁️ Uploading {name}...")
                    upload_result = await client.beta.files.upload(file=(name, io.BytesIO(file_content)))
                    anthropic_file_id = upload_result.id
                    await Files.update_file_metadata_by_id(
                        file_id, {"anthropic_file_ids": {**cached, scope: anthropic_file_id}}
                    )
                    logger.info(f"☁️ Uploaded {file_id} → {anthropic_file_id}")
                    await status.complete(f"☁️ Uploaded {name}")
                except Exception as e:
                    await failed(name, str(e))
                    continue

            known = pinned.get(file_id, set())
            places = known or {anchors[file_id]}
            if mounted_from is None or max(places) < mounted_from:
                places = places | {newest}
            for msg_idx in sorted(places):
                blocks_by_user_msg.setdefault(msg_idx, []).append(
                    {"type": "container_upload", "file_id": anthropic_file_id}
                )
                if msg_idx not in known:
                    markers.append(self._create_metadata_marker("upload", f"{file_id}:{name}", messagenum=msg_idx))
            uploaded[file_id] = name

        return blocks_by_user_msg, markers, uploaded

    async def _validate_and_get_skills(
        self,
        skill_names: List[str],
        api_key: str,
        __event_emitter__: Optional[Callable[[Dict[str, Any]], Awaitable[None]]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Validate user-specified skill names against the Anthropic List Skills API.

        Skills can be specified as:
        - Anthropic skills: Short names like "pptx", "xlsx", "docx", "pdf"
        - Custom skills: Full IDs like "skill_01AbCdEfGhIjKlMnOpQrStUv"

        Validation results are cached per API key to avoid repeated API calls.

        Args:
            skill_names: List of skill names/IDs from user's SKILLS valve
            api_key: Anthropic API key
            __event_emitter__: Optional event emitter for status updates

        Returns:
            List of validated skill configurations for the container parameter
        """
        if not skill_names:
            return []

        status = StatusEmitter(__event_emitter__) if __event_emitter__ else None

        async def emit_status(description: str, *, done: bool = False, hidden: bool | None = None) -> None:
            """Emit a status update via StatusEmitter."""
            if status:
                await status.emit(description, done=done, hidden=hidden)

        async def emit_notification(content: str, *, type: str = "warning") -> None:
            """Emit a notification via StatusEmitter."""
            if status:
                await status.notification(content, type=type)

        # Initialize cache for this API key if needed
        if api_key not in self._validated_skills_cache:
            self._validated_skills_cache[api_key] = {}

        cache = self._validated_skills_cache[api_key]

        # Check which skills need validation
        skills_to_validate = [s for s in skill_names if s not in cache]

        # If we have skills to validate, fetch from API
        if skills_to_validate:
            logger.debug(
                f"🔧 Validating {len(skills_to_validate)} skills via API: {skills_to_validate}"
            )

            await emit_status("🔧 Validating Skills...", hidden=True)

            try:
                client = self._build_anthropic_client(api_key)

                # Fetch all available skills
                available_skills = {}

                def index_skill(info: dict[str, Any]) -> None:
                    """Index a skill under its id/display_title and common format aliases (xlsx/pptx/docx/pdf)."""
                    skill_id = info.get("id", "")
                    display_title = info.get("display_title", "") or skill_id
                    for key in (skill_id, skill_id.lower(), display_title.lower()):
                        if key:
                            available_skills[key] = info
                    haystack = f"{skill_id} {display_title}".lower()
                    if "xlsx" in haystack or "excel" in haystack or "spreadsheet" in haystack:
                        available_skills.setdefault("xlsx", info)
                    if "pptx" in haystack or "powerpoint" in haystack or "presentation" in haystack:
                        available_skills.setdefault("pptx", info)
                    if "docx" in haystack or "word" in haystack or "document" in haystack:
                        available_skills.setdefault("docx", info)
                    if "pdf" in haystack:
                        available_skills.setdefault("pdf", info)

                # Fetch Anthropic skills
                try:
                    anthropic_skills = await client.beta.skills.list(
                        source="anthropic", betas=["skills-2025-10-02"]
                    )
                    for skill in anthropic_skills.data:
                        # Store by both id and display_title for flexible matching
                        info = {
                            "id": skill.id,
                            "type": "anthropic",
                            "source": "anthropic",
                            "display_title": getattr(skill, "display_title", skill.id),
                            "latest_version": getattr(
                                skill, "latest_version", "latest"
                            ),
                        }
                        index_skill(info)
                except Exception as e:
                    logger.warning(f"Failed to fetch Anthropic skills: {e}")

                # Fetch custom skills
                try:
                    custom_skills = await client.beta.skills.list(
                        source="custom", betas=["skills-2025-10-02"]
                    )
                    for skill in custom_skills.data:
                        info = {
                            "id": skill.id,
                            "type": "custom",
                            "source": "custom",
                            "display_title": getattr(skill, "display_title", skill.id),
                            "latest_version": getattr(
                                skill, "latest_version", "latest"
                            ),
                        }
                        index_skill(info)
                except Exception as e:
                    logger.warning(f"Failed to fetch custom skills: {e}")

                logger.debug(f"🔧 Found {len(available_skills)} available skills")

                # Validate each skill
                for skill_name in skills_to_validate:
                    skill_lower = skill_name.lower().strip()

                    # Try exact match first
                    if skill_name in available_skills:
                        cache[skill_name] = available_skills[skill_name]
                        logger.debug(f"✓ Validated skill '{skill_name}' (exact match)")
                    # Try lowercase match
                    elif skill_lower in available_skills:
                        cache[skill_name] = available_skills[skill_lower]
                        logger.debug(
                            f"✓ Validated skill '{skill_name}' (case-insensitive match)"
                        )
                    else:
                        # Mark as invalid
                        cache[skill_name] = None
                        logger.warning(
                            f"✗ Invalid skill '{skill_name}' - not found in available skills"
                        )

            except Exception as e:
                logger.error(f"Failed to validate skills: {e}")
                # Mark all as failed validation
                for skill_name in skills_to_validate:
                    cache[skill_name] = None

        # Build the validated skills list
        validated_skills = []
        invalid_skills = []

        for skill_name in skill_names:
            skill_info = cache.get(skill_name)
            if skill_info:
                requested_short_id = skill_name.lower().strip()
                skill_id = (
                    requested_short_id
                    if skill_info.get("type") == "anthropic"
                    and requested_short_id in {"pptx", "xlsx", "docx", "pdf"}
                    else skill_info["id"]
                )
                validated_skills.append(
                    {
                        "type": skill_info["type"],
                        "skill_id": skill_id,
                        "version": "latest",
                    }
                )
            else:
                invalid_skills.append(skill_name)

        if invalid_skills:
            await emit_notification(
                f"⚠️ Invalid Anthropic API Skills ignored: {', '.join(invalid_skills)}. "
                "These are Anthropic API Skills, not OpenWebUI Skills."
            )

        logger.debug(f"🔧 Returning {len(validated_skills)} validated skills")
        return validated_skills
