"""Compiled Pipe method group: OpenWebUI -> Claude message/content conversion (text, images, tool_calls/tool_results, tool_result content processing). Compiled into class Pipe."""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class PipeRequestMessagesMethods:
    def _convert_messages_to_claude_format(
        self, raw_messages, rag_metadata: Optional[dict] = None
    ) -> tuple[list[dict], list[dict], list[str]]:
        """Convert a raw OpenWebUI message list into Claude system/processed messages plus extracted marker metadata."""
        processed_messages: list[Dict[str, Any]] = []
        extracted_memories = None
        previous_marker_metadata: list[str] = []
        system_messages = []
        if raw_messages is None or len(raw_messages) == 0:
            return system_messages, processed_messages, previous_marker_metadata

        # Turns OpenWebUI rebuilt from the pipe's output items (tool calls,
        # thinking) come back as assistant/tool runs; rebuild them in one go.
        raw_messages = group_item_runs(raw_messages)

        # The message the user just wrote. Up to OpenWebUI 0.12 it is the last
        # one; 0.13 appends hidden tool results (skill list, memories, attached
        # knowledge) after it, so it is the last *user* message instead.
        current_user_i = max(
            (i for i, m in enumerate(raw_messages) if m.get("role") == "user"), default=-1
        )
        if any(m.get("role") == "assistant" for m in raw_messages[current_user_i + 1 :]):
            current_user_i = -1  # already answered (continue a response): nothing volatile to place

        for i, msg in enumerate(raw_messages):
            role = msg.get("role")
            raw_content = msg.get("content")

            if role == "__item_run__":
                for pmsg in rebuild_run(msg["messages"]):
                    if pmsg["role"] == "assistant":
                        extracted_metadata = self._clean_item_run_text(pmsg)
                        if extracted_metadata:
                            previous_marker_metadata.extend(extracted_metadata)
                        if not pmsg["content"]:
                            continue
                    processed_messages.append(pmsg)
                continue

            # OpenAI-style tool result messages (role: "tool") are not valid for
            # Anthropic's API.  Convert them to role: "user" + type: "tool_result"
            # blocks.  Batch consecutive tool messages into a single user message
            # so the API always sees alternating user/assistant turns.
            if role == "tool":
                tool_use_id = msg.get("tool_call_id", "")
                content_str = (
                    raw_content
                    if isinstance(raw_content, str)
                    else (raw_content[0].get("text", "") if isinstance(raw_content, list) and raw_content else "")
                )
                tool_result_block: dict = {
                    "type": "tool_result",
                    "tool_use_id": tool_use_id,
                    "content": content_str,
                }
                # Merge into the preceding user message if it already holds
                # tool_result blocks (i.e. a previous role: "tool" message was
                # already converted), otherwise open a new user message.
                if (
                    processed_messages
                    and processed_messages[-1].get("role") == "user"
                    and isinstance(processed_messages[-1].get("content"), list)
                    and processed_messages[-1]["content"]
                    and isinstance(processed_messages[-1]["content"][0], dict)
                    and processed_messages[-1]["content"][0].get("type") == "tool_result"
                ):
                    processed_messages[-1]["content"].append(tool_result_block)
                else:
                    processed_messages.append({"role": "user", "content": [tool_result_block]})
                logger.debug(f"Converted role=tool → tool_result block (id={tool_use_id!r})")
                continue

            # Historical assistant turns may carry tool calls serialized as
            # <details type="tool_calls"> HTML (OpenWebUI stores flat strings
            # only). Parse them back into structured tool_use/tool_result
            # blocks so Claude sees its own prior tool usage and doesn't
            # re-execute tools on follow-up turns.
            if (
                role == "assistant"
                and isinstance(raw_content, str)
                and '<details type="tool_calls"' in raw_content
            ):
                parsed_msgs = self._parse_assistant_tool_calls_string(raw_content)
                if parsed_msgs:
                    for pmsg in parsed_msgs:
                        if pmsg["role"] == "assistant":
                            extracted_metadata = self._extract_metadata_marker_from_message(pmsg)
                            if extracted_metadata:
                                previous_marker_metadata.extend(extracted_metadata)
                        processed_messages.append(pmsg)
                    continue

            claude_message = self._convert_content_to_claude_format(raw_content, role=role)
            if not claude_message:
                continue
            if role == "system":
                for block in claude_message:
                    text = block["text"]

                    # Driven by what actually arrived, not by the user's memory
                    # toggle: OpenWebUI injects based on the request's
                    # `features.memory` and an admin ConfigVar, so the toggle can
                    # read "off" while memories are in the prompt. Missing that
                    # case costs a full prefix rewrite every turn. The helper
                    # short-circuits on a substring scan when nothing is there.
                    cleaned_text, extracted_memories = (
                        self._extract_and_remove_memories(text)
                    )

                    if extracted_memories:
                        logger.debug(
                            f"✓ Extracted User Context: {len(extracted_memories)}c, "
                            f"system prompt now {len(cleaned_text)}c"
                        )

                    # Update block with cleaned text
                    block["text"] = cleaned_text

                    # Only add non-empty blocks to system (cache_control will be added later to last block only)
                    if block["text"].strip():
                        system_messages.append(block)
            else:
                # Wrap as dict so _extract_metadata_marker_from_message can check role
                # and modify content blocks in-place to strip markers
                wrapped_msg = {"role": role, "content": claude_message}
                extracted_metadata = self._extract_metadata_marker_from_message(
                    wrapped_msg
                )
                if extracted_metadata:
                    previous_marker_metadata.extend(extracted_metadata)

                processed_messages.append(wrapped_msg)

                if i == current_user_i:
                    # Volatile context has to end up in trailing blocks of its
                    # own, so the cache breakpoint can sit right before it. RAG
                    # first, then memories -- RAG arrives merged into the prose
                    # by OpenWebUI, memories are appended by us.
                    self._split_rag_into_trailing_block(processed_messages[-1], rag_metadata)

                    if extracted_memories:
                        processed_messages[-1]["content"].append(
                            {
                                "type": "text",
                                "text": f"{MEMORY_CONTEXT_APPENDIX_HEADER}{extracted_memories}",
                            }
                        )

        # Client-side compaction trim: drop messages before the last compaction
        # block. The API would ignore them anyway but this saves bandwidth and
        # avoids sending stale context over the wire.
        last_compaction_idx = -1
        for idx, msg in enumerate(processed_messages):
            if msg.get("role") == "assistant":
                for block in msg.get("content", []):
                    if isinstance(block, dict) and block.get("type") == "compaction":
                        last_compaction_idx = idx
                        break
        if last_compaction_idx > 0:
            dropped = len(processed_messages[:last_compaction_idx])
            processed_messages = processed_messages[last_compaction_idx:]
            logger.info(
                f"Compaction trim: dropped {dropped} messages before compaction boundary"
            )

        return system_messages, pair_tool_results(processed_messages), previous_marker_metadata

    def _clean_item_run_text(self, message: dict) -> list[str]:
        """Strip what only the end of a turn adds to its text: diagnostics block, metadata marker.

        Nothing else is touched: the tool loop sent these blocks unchanged
        mid-turn, and the replay has to match them byte for byte.
        """
        for block in message["content"]:
            if block.get("type") == "text":
                block["text"] = PATTERN_CACHE_DIAGNOSTICS_BLOCK.sub("", block["text"])
        extracted = self._extract_metadata_marker_from_message(message)
        message["content"] = [
            b for b in message["content"] if b.get("type") != "text" or b.get("text", "").strip()
        ]
        return extracted or []

    @staticmethod
    def _media_text(kind: str, transcript: str = "") -> str:
        """What Claude gets instead of an audio or video part (OpenWebUI 0.14 Audio/Video Input)."""
        media = "audio" if kind == "input_audio" else "video"
        if transcript:
            return f"[Transcript of the attached {media} file]\n{transcript}"
        return (
            f"[The user attached {media}, which Claude cannot read, and there is no transcript. Tell them to switch off "
            f"'{media.capitalize()} Input' in this model's capabilities, so Open WebUI transcribes the file, "
            "and to upload it again.]"
        )

    async def _replace_media_parts(
        self, messages: List[dict], metadata: Optional[dict], user: Optional[dict], files: Any, status: Any
    ) -> None:
        """Replace audio and video parts with their stored transcript, or with a note that Claude cannot read them.

        OpenWebUI 0.14 adds them for models with the Audio/Video Input capability
        and then leaves the file out of the normal file context. The parts carry
        no file id; metadata["media_file_ids"] lists the ids in the same order.
        """
        parts = [
            (message, index, item["type"])
            for message in messages
            if isinstance(message.get("content"), list)
            for index, item in enumerate(message["content"])
            if isinstance(item, dict) and item.get("type") in ("input_audio", "video_url")
        ]
        if not parts:
            return
        ids = (metadata or {}).get("media_file_ids") or []
        if len(ids) != len(parts) or not FILES_AVAILABLE:
            ids = [None] * len(parts)  # one could not be loaded: which id belongs to which part is unknown
        # Sent as text of its own already (request/files.py).
        full_text_ids = await self._full_text_file_ids(files, metadata, user) if any(ids) else set()
        last_user = next((m for m in reversed(messages) if m.get("role") == "user"), None)
        unread = False
        for (message, index, kind), file_id in zip(parts, ids):
            if file_id in full_text_ids:
                media = "audio" if kind == "input_audio" else "video"
                text = f"[Attached {media} file: its transcript is in this conversation as a source.]"
            else:
                transcript = ""
                try:
                    file = await self._load_file(file_id, user) if file_id else None
                    if file:
                        transcript = str((file.data or {}).get("content") or "").strip()
                except Exception as e:
                    logger.warning(f"Transcript of file {file_id} not loaded: {e}")
                text = self._media_text(kind, transcript)
                unread = unread or (not transcript and message is last_user)
            message["content"] = [
                {"type": "text", "text": text} if i == index else item for i, item in enumerate(message["content"])
            ]
        if unread:
            await status.notification(
                "Claude cannot read audio or video. Switch off Audio Input and Video Input for this model, "
                "so Open WebUI transcribes the file, and upload it again."
            )

    def _convert_content_to_claude_format(
        self, content: Union[str, List[dict], None], role: str = "user"
    ) -> List[dict]:
        """
        Process content from OpenWebUI format to Claude API format.
        Handles text, images, PDFs, tool_calls, and tool_results according to
        Anthropic API documentation.
        Filters out empty text blocks to prevent API errors.
        """
        if content is None:
            return []

        if isinstance(content, str):
            if role == "assistant":
                return self._legacy_assistant_blocks(content)

            # Only return non-empty text blocks
            if content.strip():
                return [{"type": "text", "text": content}]
            else:
                return []

        processed_content = []
        for item in content:
            if item.get("type") == "text":
                text_content = item.get("text", "")
                # Only add non-empty text blocks (Anthropic API requirement)
                if text_content.strip():
                    processed_content.append({"type": "text", "text": text_content})

            elif item.get("type") == "image_url":
                image_url = item.get("image_url", {}).get("url", "")

                if image_url.startswith("data:image"):
                    # Handle base64 encoded image data
                    try:
                        header, encoded = image_url.split(",", 1)
                        mime_type = header.split(":")[1].split(";")[0]

                        # Resolve the real format from the bytes and transcode if
                        # needed. OpenWebUI's mime label is not trustworthy --
                        # see _resolve_image_for_anthropic.
                        try:
                            raw_bytes = base64.b64decode(encoded)
                        except Exception as decode_ex:
                            logger.debug(f" Image base64 decode failed: {decode_ex}")
                            processed_content.append(
                                {
                                    "type": "text",
                                    "text": "[Image data could not be decoded - invalid base64 format]",
                                }
                            )
                            continue

                        mime_type, encoded, image_error = self._resolve_image_for_anthropic(
                            mime_type, encoded, raw_bytes
                        )
                        if image_error:
                            processed_content.append({"type": "text", "text": image_error})
                            continue

                        # Check image size - API has 32MB request limit, but be conservative
                        MAX_IMAGE_SIZE = 25 * 1024 * 1024  # 25 MB (conservative)
                        try:
                            decoded_bytes = base64.b64decode(encoded)
                            if len(decoded_bytes) > MAX_IMAGE_SIZE:
                                logger.debug(
                                    f" Image too large: {len(decoded_bytes)} bytes"
                                )
                                processed_content.append(
                                    {
                                        "type": "text",
                                        "text": f"[Image too large for Anthropic API. Max size: 25MB, received: {len(decoded_bytes)//1024//1024}MB]",
                                    }
                                )
                                continue
                        except Exception as decode_ex:
                            logger.debug(f" Image base64 decode failed: {decode_ex}")
                            processed_content.append(
                                {
                                    "type": "text",
                                    "text": "[Image data could not be decoded - invalid base64 format]",
                                }
                            )
                            continue

                        processed_content.append(
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": mime_type,
                                    "data": encoded,
                                },
                            }
                        )

                    except ValueError as e:
                        logger.debug(f"Error parsing image data URL: {e}")
                        processed_content.append(
                            {
                                "type": "text",
                                "text": "[Error processing image - invalid data URL format]",
                            }
                        )
                    except Exception as e:
                        logger.debug(f"Unexpected error processing image: {e}")
                        processed_content.append(
                            {
                                "type": "text",
                                "text": "[Unexpected error processing image]",
                            }
                        )
                else:
                    # For image URLs (not base64), Claude API supports URL references
                    if image_url.startswith(("http://", "https://")):
                        processed_content.append(
                            {
                                "type": "image",
                                "source": {"type": "url", "url": image_url},
                            }
                        )
                    else:
                        processed_content.append(
                            {
                                "type": "text",
                                "text": f"[Invalid image URL format: {image_url}. Only HTTP/HTTPS URLs are supported]",
                            }
                        )

            elif item.get("type") == "tool_calls":
                converted_calls = self._process_tool_calls(item)
                processed_content.extend(converted_calls)

            elif item.get("type") == "tool_results":
                converted_results = self._process_tool_results(item)
                processed_content.extend(converted_results)

            elif item.get("type") in ("input_audio", "video_url"):
                # Normally replaced before (_replace_media_parts).
                processed_content.append({"type": "text", "text": self._media_text(item["type"])})

            else:
                logger.debug(
                    f" Unknown content type: {item.get('type')}, converting to text"
                )
                processed_content.append(
                    {
                        "type": "text",
                        "text": f"[Unsupported content type: {item.get('type')}]",
                    }
                )

        return processed_content

    def _process_tool_calls(self, tool_calls_item):
        """Convert OpenWebUI tool_calls format to Claude tool_use format."""
        claude_tool_uses = []
        if "tool_calls" in tool_calls_item:
            for tool_call in tool_calls_item["tool_calls"]:
                if tool_call.get("type") == "function" and "function" in tool_call:
                    function_def = tool_call["function"]
                    claude_tool_uses.append({
                        "type": "tool_use",
                        "id": tool_call.get("id", ""),
                        "name": function_def.get("name", ""),
                        "input": function_def.get("arguments", {}),
                    })
        return claude_tool_uses

    def _process_tool_results(self, tool_results_item):
        """Convert OpenWebUI tool_results format to Claude tool_result format."""
        claude_tool_results = []
        if "results" in tool_results_item:
            for result_item in tool_results_item["results"]:
                if "call" in result_item and "result" in result_item:
                    tool_call = result_item["call"]
                    tool_use_id = tool_call.get("id", "")
                    if tool_use_id:
                        claude_tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": tool_use_id,
                            "content": self._convert_tool_result_content(str(result_item["result"])),
                        })
        return claude_tool_results

    # What the Anthropic API accepts as an image block.
    ANTHROPIC_IMAGE_TYPES = ("image/jpeg", "image/png", "image/gif", "image/webp")

    # ISO-BMFF brands identifying a HEIF-family still image. iPhone photos use
    # heic/heix; mif1/msf1 appear on images written by other encoders.
    _HEIF_BRANDS = frozenset({
        b"heic", b"heix", b"hevc", b"hevx", b"heim", b"heis", b"hevm", b"hevs",
        b"mif1", b"msf1",
    })
    _AVIF_BRANDS = frozenset({b"avif", b"avis"})

    @classmethod
    def _sniff_image_media_type(cls, raw: bytes) -> Optional[str]:
        """Identify an image from its leading bytes, ignoring any declared type.

        Necessary because OpenWebUI's label is wrong in two different ways
        (both in MessageInput.svelte):

          * Its HEIC branch tests `file.type === 'image/heic'` exactly, so
            `image/heif`, the `*-sequence` variants, and the very common case of
            an empty `file.type` skip conversion entirely.
          * When conversion DOES run, the resulting JPEG is re-wrapped with
            `new File([blob], name, { type: file.type })` -- the ORIGINAL type.
            So a successfully converted image still arrives labelled HEIC.

        The bytes are the only reliable source.
        """
        if raw.startswith(b"\xff\xd8\xff"):
            return "image/jpeg"
        if raw.startswith(b"\x89PNG\r\n\x1a\n"):
            return "image/png"
        if raw[:6] in (b"GIF87a", b"GIF89a"):
            return "image/gif"
        if raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
            return "image/webp"
        # ISO-BMFF: size, then "ftyp", then the brand.
        if raw[4:8] == b"ftyp":
            brand = raw[8:12]
            if brand in cls._AVIF_BRANDS:
                return "image/avif"
            if brand in cls._HEIF_BRANDS:
                return "image/heic"
        return None

    @staticmethod
    def _transcode_image_to_jpeg(raw: bytes, media_type: str) -> Optional[bytes]:
        """Re-encode an image the API rejects into JPEG, or None if impossible.

        AVIF needs nothing extra (Pillow 11.3+ decodes it). HEIF does: Pillow
        ships no HEIF decoder for licensing reasons, so it needs pillow-heif,
        declared in the pipe's requirements header.
        """
        try:
            import io

            from PIL import Image

            if media_type == "image/heic":
                try:
                    import pillow_heif

                    pillow_heif.register_heif_opener()
                except ImportError:
                    logger.warning(
                        "HEIC image received but pillow-heif is not installed; "
                        "re-import the pipe so OpenWebUI installs its requirements"
                    )
                    return None

            img = Image.open(io.BytesIO(raw))
            # JPEG has no alpha channel, and a palette or 16-bit source has to be
            # reduced before saving.
            if img.mode not in ("RGB", "L"):
                img = img.convert("RGB")
            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=90, optimize=True)
            return buf.getvalue()
        except Exception as e:
            logger.warning(f"Image transcode to JPEG failed ({media_type}): {e}")
            return None

    @classmethod
    def _resolve_image_for_anthropic(
        cls, declared_type: str, encoded: str, raw: bytes
    ) -> tuple[str, str, Optional[str]]:
        """Return (media_type, base64_data, error_text).

        ``error_text`` is None on success; otherwise it is the placeholder to
        show in place of the image.
        """
        sniffed = cls._sniff_image_media_type(raw)

        # Trust the bytes. This alone repairs the mislabelled-JPEG case, which
        # needs no transcoding at all.
        effective = sniffed or declared_type
        if effective in cls.ANTHROPIC_IMAGE_TYPES:
            if sniffed and sniffed != declared_type:
                logger.debug(
                    f"Image declared as {declared_type} is actually {sniffed}; "
                    f"correcting media_type"
                )
            return effective, encoded, None

        if effective in ("image/heic", "image/avif"):
            jpeg = cls._transcode_image_to_jpeg(raw, effective)
            if jpeg is not None:
                logger.debug(
                    f"Transcoded {effective} -> image/jpeg "
                    f"({len(raw)} -> {len(jpeg)} bytes)"
                )
                return "image/jpeg", base64.b64encode(jpeg).decode("ascii"), None
            label = "HEIC/HEIF" if effective == "image/heic" else "AVIF"
            return effective, encoded, (
                f"[{label} image could not be converted on the server. "
                f"Anthropic accepts JPEG, PNG, GIF and WebP.]"
            )

        logger.debug(f" Unsupported image mime type: {effective}")
        return effective, encoded, (
            f"[Image type {effective} not supported. "
            f"Supported formats: JPEG, PNG, GIF, WebP]"
        )

    @staticmethod
    def _split_rag_into_trailing_block(msg: dict, rag_metadata: Optional[dict] = None) -> bool:
        """Move OpenWebUI's RAG template out of the prose into its own trailing
        text block. Returns True when something was moved.

        OpenWebUI merges the retrieved context straight INTO the existing text
        block and PREPENDS it (`utils/misc.py::update_message_content` with
        append=False), so prose and volatile context share one block. That makes
        the volatile part unexcludable: a cache breakpoint marks the end of a
        prefix, so there is no way to cache the question without also caching
        chunks that will be different -- or gone -- next turn. The pipe could
        only retreat a whole message, giving up the current question and the
        preceding assistant answer as well.

        Splitting it out makes the rule uniform with relocated memories: every
        volatile block trails the stable content, and the breakpoint goes on the
        last stable block.

        The text is moved VERBATIM, so what the model reads is unchanged except
        for its position: the context now follows the question instead of
        preceding it. That is the deliberate trade -- Anthropic's "documents
        early" advice is a soft quality heuristic aimed at stable documents,
        while a re-retrieved chunk set inside the cached prefix costs a full
        prefix rewrite on every single turn. Stable documents (native PDF
        upload) are untouched by this and keep their leading position.
        """
        content = msg.get("content")
        if not isinstance(content, list):
            return False

        # Which text is the template comes from OpenWebUI itself, not from its
        # wording (admins edit it; 0.13.5 dropped the "### Task:" heading):
        # `sources` lists what was retrieved and `base_user_prompt` is the first
        # text item before the rendered template was put in front of every text
        # item. Whatever precedes that suffix is the template. The pattern is
        # the fallback for requests without both fields.
        # OpenWebUI 0.14 leaves its <attached_files> block out of base_user_prompt
        # and, with images attached, sends it as a text item of its own. It comes
        # back in front of the prompt every turn, so it is not template either.
        md = rag_metadata or {}
        base = md.get("base_user_prompt")
        rag_prefix = None
        if md.get("sources") and isinstance(base, str) and base:
            first = next(
                (b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"),
                "",
            )
            prefix = first[: -len(base)] if first.endswith(base) else first
            if prefix.endswith("\n</attached_files>\n\n") and "<attached_files>\n" in prefix:
                prefix = prefix[: prefix.rindex("<attached_files>\n")]
            if prefix != first and "<source" in prefix:
                rag_prefix = prefix

        extracted: list[str] = []
        for block in content:
            if not isinstance(block, dict) or block.get("type") != "text":
                continue
            text = block.get("text", "")
            if rag_prefix is not None:
                if not text.startswith(rag_prefix):
                    continue
                if rag_prefix.strip() not in extracted:
                    extracted.append(rag_prefix.strip())
                # Unstripped: the next turn replays exactly this text.
                block["text"] = text[len(rag_prefix):]
                continue
            match = PATTERN_RAG_MESSAGE.search(text)
            if not match:
                continue
            extracted.append(match.group(0))
            # Strip, so a leftover newline cannot itself become cache drift.
            block["text"] = (text[: match.start()] + text[match.end():]).strip()

        if not extracted:
            return False

        # A message that was nothing but RAG would leave an empty text block,
        # which the API rejects.
        msg["content"] = [
            b for b in content
            if not (isinstance(b, dict) and b.get("type") == "text" and not b.get("text", "").strip())
        ]
        msg["content"].append({"type": "text", "text": "\n\n".join(extracted)})
        logger.debug(
            f"📋 RAG: moved {len(extracted)} block(s) into a trailing content block "
            f"(found via {'metadata' if rag_prefix is not None else 'template pattern'})"
        )
        return True

    @staticmethod
    def _canonical_tool_result_text(text: str) -> str:
        """The one text form a tool result has, live in the tool loop and on replay.

        The `<details result="...">` attribute stores JSON compacted and plain
        text JSON-quoted (see `_format_tool_result_block`). If the live loop sent
        the tool's raw string instead, every later turn would replay different
        bytes and lose the prompt cache from the first tool result on. Valid JSON
        is compacted, a JSON string literal is unwrapped, anything else is kept.
        """
        try:
            parsed = json.loads(text)
        except (ValueError, TypeError):
            return text
        if isinstance(parsed, str):
            return parsed
        return json.dumps(parsed, ensure_ascii=False)

    def _convert_tool_result_content(self, result_str, user=None):
        """
        Convert a raw client-tool result string into Anthropic tool_result content.

        Detects `data:image/<fmt>;base64,...` data URIs (as produced by e.g. a
        file-reading tool returning a PNG/JPEG) and converts them into real
        Anthropic image blocks instead of sending the raw base64 as TEXT - the
        same image costs ~1.5k tokens as an image block vs. ~170k tokens as
        text, and Claude can actually see it. Mixed text+image output is split
        into ordered text/image blocks; non-image output is returned unchanged
        (as a plain string) except for a token-count backstop
        (UserValves.TOOL_RESULT_MAX_TOKENS) that truncates runaway tool text.

        Returns either a plain string (old behavior: no image, no truncation)
        or a list of Anthropic content blocks (text/image).
        """
        if not isinstance(result_str, str) or not result_str:
            return result_str

        matches = list(PATTERN_TOOL_RESULT_DATA_IMAGE.finditer(result_str))
        if not matches:
            return self._truncate_tool_result_text(result_str, user)

        blocks = []
        last_end = 0
        for match in matches:
            prefix = result_str[last_end:match.start()]
            if prefix.strip():
                blocks.append({"type": "text", "text": self._truncate_tool_result_text(prefix, user)})
            blocks.append(
                self._build_tool_result_image_block(match.group("mime"), match.group("data"), user)
            )
            last_end = match.end()

        suffix = result_str[last_end:]
        if suffix.strip():
            blocks.append({"type": "text", "text": self._truncate_tool_result_text(suffix, user)})

        return blocks if blocks else result_str

    def _tool_result_file_images(self, files, user=None) -> list:
        """Image blocks for the data-URI images among process_tool_result's files.

        OpenWebUI moves data-URI images out of a tool result into its files and
        leaves a placeholder in the text ("[image]" on 0.12+, "... Image file
        read successfully." for a bare data URI), so the model never saw them.
        The files still go to the chat as before.
        """
        blocks = []
        for file in files or []:
            url = file.get("url") if isinstance(file, dict) and file.get("type") == "image" else None
            match = PATTERN_TOOL_RESULT_DATA_IMAGE.fullmatch(url) if isinstance(url, str) else None
            if match:
                blocks.append(self._build_tool_result_image_block(match.group("mime"), match.group("data"), user))
        return blocks

    def _truncate_tool_result_text(self, text: str, user=None) -> str:
        """
        Backstop against a runaway non-image tool result blowing the context
        window. Truncates to UserValves.TOOL_RESULT_MAX_TOKENS (estimated as
        len//4 chars). 0 disables the guard. Image blocks are exempt - they
        are already cheap after conversion.
        """
        if not text:
            return text
        max_tokens = 50000
        try:
            user_valves = user.get("valves") if isinstance(user, dict) else None
            if user_valves is not None:
                max_tokens = getattr(user_valves, "TOOL_RESULT_MAX_TOKENS", 50000)
        except Exception:
            pass
        if not max_tokens or max_tokens <= 0:
            return text
        max_chars = max_tokens * 4
        if len(text) <= max_chars:
            return text
        logger.debug(f" Tool result text truncated: {len(text)}c > {max_chars}c limit")
        return text[:max_chars] + "\n[tool result truncated: exceeded TOOL_RESULT_MAX_TOKENS]"

    def _get_tool_result_image_max_dims(self, user=None) -> tuple[int, int]:
        """
        Read the user's OpenWebUI image-compression max dimensions from
        __user__["settings"]["ui"] (keys "imageCompression" bool and
        "imageCompressionSize" {"width":.., "height":..}). Falls back to a
        1568px long-edge cap (Anthropic's own recommended max before it
        downscales anyway) when compression is off or dims aren't set.
        """
        default_dim = 1568
        try:
            ui_settings = (user or {}).get("settings", {}).get("ui", {}) or {}
            if ui_settings.get("imageCompression"):
                size = ui_settings.get("imageCompressionSize") or {}
                width = size.get("width")
                height = size.get("height")
                width = int(width) if width not in (None, "") else None
                height = int(height) if height not in (None, "") else None
                if width and height:
                    return width, height
        except Exception as e:
            logger.debug(f" Failed to read imageCompressionSize, using default: {e}")
        return default_dim, default_dim

    def _build_tool_result_image_block(self, mime_type: str, encoded: str, user=None) -> dict:
        """
        Decode a base64 image payload extracted from a tool result into an
        Anthropic image content block, downscaling it per
        _get_tool_result_image_max_dims() to keep token cost low. Falls back
        to the original image (if under the 25MB cap) or a text placeholder
        on any decode/resize failure - mirrors the size-cap approach used for
        image_url content blocks above.
        """
        media_type = f"image/{mime_type}"
        MAX_IMAGE_SIZE = 25 * 1024 * 1024  # 25 MB (conservative, matches the image_url path)

        try:
            decoded_bytes = base64.b64decode(encoded)
        except Exception as decode_ex:
            logger.debug(f" Tool result image base64 decode failed: {decode_ex}")
            return {"type": "text", "text": "[Image data could not be decoded - invalid base64 format]"}

        final_bytes = decoded_bytes
        final_media_type = media_type

        if PIL_AVAILABLE:
            try:
                import io

                max_w, max_h = self._get_tool_result_image_max_dims(user)
                with PILImage.open(io.BytesIO(decoded_bytes)) as img:
                    img.load()
                    width, height = img.size
                    if width > max_w or height > max_h:
                        scale = min(max_w / width, max_h / height)
                        new_size = (max(1, round(width * scale)), max(1, round(height * scale)))
                        if img.mode == "P":
                            img = img.convert("RGBA")
                        resized = img.resize(new_size, PILImage.LANCZOS)
                        buf = io.BytesIO()
                        resized.save(buf, format="PNG")
                        final_bytes = buf.getvalue()
                        final_media_type = "image/png"
            except Exception as resize_ex:
                logger.debug(f" Tool result image resize failed, sending original: {resize_ex}")
                final_bytes = decoded_bytes
                final_media_type = media_type

        if len(final_bytes) > MAX_IMAGE_SIZE:
            logger.debug(f" Tool result image too large: {len(final_bytes)} bytes")
            return {
                "type": "text",
                "text": f"[Image too large for Anthropic API. Max size: 25MB, received: {len(final_bytes)//1024//1024}MB]",
            }

        return {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": final_media_type,
                "data": base64.b64encode(final_bytes).decode("ascii"),
            },
        }
