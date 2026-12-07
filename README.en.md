# RTV Slovenija for Kodi

**English** | [Slovenščina](README.md)

Unofficial Kodi addons for the **RTV Slovenija (365) archive** — television and radio, one for radio, one for television:

| Addon | Name | Contents |
|---|---|---|
| `plugin.video.rtvslo365` | Televizija Slovenija | Video |
| `plugin.audio.rtvslo365` | Radio Slovenija | Audio |

## Features

- Live playback of television and radio channels
- Browse shows by name (A–Ž) or by the latest additions to the archive
- Free-text search across the whole archive
- Show lists for individual series, paginated
- Video plays as HLS, radio as a progressive MP3 stream
- Radio items play in the music player, television items in the video player

## Installation

1. Download both zips from the [latest release](../../releases/latest) page.
2. In Kodi: **Settings → Add-ons → Install from zip file**, and pick each zip separately.
3. **Enable them.** Addons installed from a zip file rather than the official repository arrive **disabled** — go to **Add-ons → My add-ons**, find each addon and enable it. This is required by Kodi's security rule for unknown sources.

Requires Kodi 19 (Matrix) or newer; tested on Kodi 21.3 on Raspberry Pi OS with a Pi 5.

## Settings

Both addons have a single setting, **API client ID**. A default value is built in. The setting is exposed because RTV can rotate the key at any time — if browsing or playback suddenly stops working, updating this value may be the fix, without waiting for a new addon release.

## How it works

The addons talk to the public "ava" API, which RTV Slovenija makes available, and hand Kodi only a URL pointing at RTV's own streaming servers. Nothing is copied, cached or redistributed.

The more modern "4d" API rejects unauthenticated requests, but "ava" still serves the archive, which is what makes the addons work.

I have not verified this, but the API is probably geographically restricted and available only in Slovenia.

## Disclaimer

This is not an official project, is not affiliated with RTV Slovenija and does not represent it. All content, trademarks and streams belong to their respective owners. The addons provide only a browsing interface — all media is streamed directly from RTV's servers in accordance with their terms of use. If RTV objects to the project, it will be removed on request.

## Development

Made with AI assistance using the Lurus Code tool and the Lura model.

`shared/main.py` is the single source of truth for both addons. It detects which addon it is running under and filters the archive accordingly ("audio" or "video", or "radio" + "mixed" or "tv" + "mixed").

```
kodi-rtvslo/
├── shared/main.py              # single source of truth
├── plugin.video.rtvslo365/     # TV addon (addon.xml, main.py copy, settings)
├── plugin.audio.rtvslo365/     # radio addon
├── build.sh                    # syncs main.py into both addons, builds zips
└── LICENSE
```

Edit `shared/main.py`, then run:

```sh
./build.sh
```

The script copies the shared file into both addons and produces `build/<addon>-<version>.zip`, ready to use.

To bump the version, edit `version="..."` in **both** `addon.xml` files.

## Licence

GPL-2.0, copyleft. See [LICENSE](LICENSE).
