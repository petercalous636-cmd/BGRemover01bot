import logging
import os
from io import BytesIO

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters
from rembg import remove
from PIL import Image

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "👋 Hi! I'm BGRemover01Bot.\n\n"
        "Send me a photo and I'll remove the background for you.\n"
        "Tip: send it as a *file/document* instead of a compressed photo for full resolution.",
        parse_mode="Markdown",
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Just send me any photo (as a photo or as a file/document for full resolution) "
        "and I'll send back a version with the background removed as a transparent PNG."
    )


async def process_image(update: Update, context: ContextTypes.DEFAULT_TYPE, file_bytes: bytes) -> None:
    processing_msg = await update.message.reply_text("⏳ Removing background...")
    try:
        input_image = Image.open(BytesIO(file_bytes)).convert("RGBA")
        output_image = remove(input_image)

        output_buffer = BytesIO()
        output_image.save(output_buffer, format="PNG")
        output_buffer.seek(0)
        output_buffer.name = "no_bg.png"

        await update.message.reply_document(document=output_buffer, filename="no_bg.png")
        await processing_msg.delete()
    except Exception as e:
        logger.exception("Error processing image")
        await processing_msg.edit_text(f"❌ Something went wrong: {e}")


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    photo = update.message.photo[-1]
    file = await context.bot.get_file(photo.file_id)
    file_bytes = await file.download_as_bytearray()
    await process_image(update, context, bytes(file_bytes))


async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    doc = update.message.document
    if doc.mime_type and doc.mime_type.startswith("image/"):
        file = await context.bot.get_file(doc.file_id)
        file_bytes = await file.download_as_bytearray()
        await process_image(update, context, bytes(file_bytes))
    else:
        await update.message.reply_text("Please send an image file.")


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable is not set")

    application = Application.builder().token(BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    application.add_handler(MessageHandler(filters.Document.IMAGE, handle_document))

    logger.info("Bot starting...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
