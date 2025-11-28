import os
import html
import discord
from telegram import Bot as TelegramBot, InputMediaPhoto
from telegram.constants import ParseMode


# DISCORD_BOT_TOKEN = "xxxxxx"

# DISCORD_CHANNEL_IDS = {
#     123456 #Your id channel
# }

# TELEGRAM_BOT_TOKEN = "TELEGRAM"
# TELEGRAM_CHAT_ID = 123456 #Your id chat


MAX_CAPTION_LEN = 900
INLINE_FOOTER_MAX_TEXT_LEN = 400

FOOTER_TEXT = (
    # footer
    # "👉 Nhóm Discord - Bot tín hiệu: https://discord.gg/traderlaso1\n"
    # "👑 Đăng ký OKX hoàn phí + vào nhóm Private: "
    # "https://www.okx.com/join/HoanPhiTLS1"
)

tg_bot = TelegramBot(token=TELEGRAM_BOT_TOKEN)

intents = discord.Intents.default()
intents.message_content = True


class DiscordToTelegramClient(discord.Client):
    async def on_ready(self):
        print(f"Đã đăng nhập Discord dưới tên: {self.user} (ID: {self.user.id})")

    async def on_message(self, message: discord.Message):

    
        print(
            "DEBUG:",
            f"author={message.author} (id={message.author.id}, bot={message.author.bot})",
            f"channel_id={message.channel.id}",
            f"content={repr(message.content)}",
        )

        if message.author == self.user:
            print(" -> Bỏ qua vì là message của chính bot bridge")
            return

        if message.channel.id not in DISCORD_CHANNEL_IDS:
            print(" -> Bỏ qua vì không thuộc kênh được cấu hình")
            return

        has_own_content = bool(
            (message.content and message.content.strip())
            or message.attachments
            or message.embeds
        )
        if not has_own_content and message.reference:
            print(" -> Bỏ qua: reply/chuyển tiếp không có nội dung riêng")
            return

        await self.forward_discord_message(message)

    async def forward_discord_message(self, message: discord.Message):
        author_name = message.author.display_name
        text = message.content or ""

        image_urls = []
        other_files = []

        for att in message.attachments:
            filename_lower = att.filename.lower()
            is_image = (
                (att.content_type and att.content_type.startswith("image/"))
                or filename_lower.endswith((".png", ".jpg", ".jpeg", ".gif", ".webp"))
            )
            if is_image:
                image_urls.append(att.url)
            else:
                other_files.append(att.url)

        if message.embeds:
            embed_text_parts = []

            for emb in message.embeds:
                title = getattr(emb, "title", None)
                desc = getattr(emb, "description", None)
                if title:
                    embed_text_parts.append(str(title))
                if desc:
                    embed_text_parts.append(str(desc))

            if embed_text_parts:
                embed_text = "\n\n".join(embed_text_parts)
                if text.strip():
                    text = text + "\n\n" + embed_text
                else:
                    text = embed_text

            for emb in message.embeds:
                image = getattr(emb, "image", None)
                if image and getattr(image, "url", None):
                    image_urls.append(image.url)

                thumb = getattr(emb, "thumbnail", None)
                if thumb and getattr(thumb, "url", None):
                    image_urls.append(thumb.url)

        seen = set()
        image_urls = [u for u in image_urls if not (u in seen or seen.add(u))]

        full_text = text.strip()
        full_text_html = html.escape(full_text)
        footer_html = html.escape(FOOTER_TEXT)

        inline_footer = (
            FOOTER_TEXT.strip()
            and full_text
            and len(full_text) <= INLINE_FOOTER_MAX_TEXT_LEN
        )

        if inline_footer:
            plain_with_footer = f"{full_text}\n\n{FOOTER_TEXT}"
            html_with_footer = (
                f"{full_text_html}\n\n"
                f"<blockquote>{footer_html}</blockquote>"
            )
        else:
            plain_with_footer = full_text
            html_with_footer = full_text_html

        if image_urls:
            caption_html = None


            if plain_with_footer and len(plain_with_footer) <= MAX_CAPTION_LEN:
                caption_html = html_with_footer
            elif full_text and len(full_text) <= MAX_CAPTION_LEN:
                caption_html = full_text_html


            if len(image_urls) > 1:
                media = []
                for i, url in enumerate(image_urls):
                    if i == 0 and caption_html:
                        media.append(
                            InputMediaPhoto(
                                media=url,
                                caption=caption_html,
                                parse_mode=ParseMode.HTML,
                            )
                        )
                    else:
                        media.append(InputMediaPhoto(media=url))

                await tg_bot.send_media_group(
                    chat_id=TELEGRAM_CHAT_ID,
                    media=media,
                )


            else:
                send_photo_kwargs = {
                    "chat_id": TELEGRAM_CHAT_ID,
                    "photo": image_urls[0],
                }
                if caption_html:
                    send_photo_kwargs["caption"] = caption_html
                    send_photo_kwargs["parse_mode"] = ParseMode.HTML

                await tg_bot.send_photo(**send_photo_kwargs)


            if full_text and len(full_text) > MAX_CAPTION_LEN:
                await tg_bot.send_message(
                    chat_id=TELEGRAM_CHAT_ID,
                    text=full_text_html,
                    parse_mode=ParseMode.HTML,
                    disable_web_page_preview=True,
                )


            for url in other_files:
                await tg_bot.send_document(
                    chat_id=TELEGRAM_CHAT_ID,
                    document=url,
                )

        else:
            if html_with_footer:
                await tg_bot.send_message(
                    chat_id=TELEGRAM_CHAT_ID,
                    text=html_with_footer,
                    parse_mode=ParseMode.HTML,
                    disable_web_page_preview=True,
                )

            for url in other_files:
                await tg_bot.send_document(
                    chat_id=TELEGRAM_CHAT_ID,
                    document=url,
                )

        print(f"Đã forward tin từ {author_name}")


if __name__ == "__main__":
    client = DiscordToTelegramClient(intents=intents)
    client.run(DISCORD_BOT_TOKEN)