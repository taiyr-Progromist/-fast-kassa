                (BOOT_LOGIN, hash_secret(BOOT_PASSWORD), hash_secret(BOOT_PIN)),
            )
            log.info("Initial administrator created.")
        else:
            log.info(
                "Administrator already exists; must_change=%s",
                admin["must_change"],
            )

    log.info("FastKassa database initialized.")


async def run_bot():
    app = (
        Application.builder()
        .token(TOKEN)
        .build()
    )

    await app.initialize()
    await post_init(app)

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", lambda update, context: start(update, context)))
    app.add_handler(MessageHandler(filters.PHOTO, photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle))

    await app.start()
    await app.updater.start_polling(drop_pending_updates=True)
    log.info("FastKassa bot is running.")

    try:
        await asyncio.Event().wait()
    finally:
        if app.updater and app.updater.running:
            await app.updater.stop()
        if app.running:
            await app.stop()
        await app.shutdown()


def main():
    if not TOKEN:
        raise RuntimeError("Не задан BOT_TOKEN в Render Environment.")
    asyncio.run(run_bot())


if __name__ == "__main__":
    main()
