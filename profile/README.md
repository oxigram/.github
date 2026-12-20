<a href="https://oxigram.dev">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/header-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/header-light.svg">
    <img alt="oxigram: the Pyrogram API you know, rebuilt in Rust" src="assets/header-light.svg" width="100%">
  </picture>
</a>

oxigram is a Pyrogram-compatible Telegram client for Python. The MTProto layer
(authorization, encryption, serialization, the update stream) is
[grammers](https://codeberg.org/Lonami/grammers), compiled into a native Rust
extension. The Pyrogram API on top of it is Python, so bots written for
Pyrogram 2.0.106 or Hydrogram run unchanged.

```sh
pip install oxigram
```

```python
from oxigram import Client, filters

app = Client("echo_bot", api_id=..., api_hash=..., bot_token="...")


@app.on_message(filters.command("start"))
async def start(client, message):
    await message.reply_text("Hi!")


app.run()
```

### Repositories

| | |
|---|---|
| [**oxigram**](https://github.com/oxigram/oxigram) | The client: Rust core, Python API, and the `pyrogram` / `hydrogram` drop-in packages |
| [**website**](https://github.com/oxigram/website) | Landing page and documentation at [oxigram.dev](https://oxigram.dev) |

### Start here

- [Documentation](https://oxigram.dev/docs/)
- [Coming from Pyrogram](https://oxigram.dev/docs/coming-from-pyrogram/): imports, the compatibility packages, session files
- [New in oxigram](https://oxigram.dev/docs/new-in-oxigram/): forum topics, quotes, message effects, stories, reactions
- [Known divergences](https://oxigram.dev/docs/divergences/) from Pyrogram

<sub>Dual-licensed MIT OR Apache-2.0.</sub>
