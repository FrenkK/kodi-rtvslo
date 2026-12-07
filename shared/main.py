# -*- coding: utf-8 -*-
"""RTV Slovenija (365) on-demand browser for Kodi - shared by the audio and video addons.

This same file ships in both plugin.audio.rtvslo and plugin.video.rtvslo; it
detects which addon it is running under and filters the archive accordingly,
so there is only one copy of the logic to maintain.

Talks to the public 'ava' API on api.rtvslo.si:
  getShowsSearch  shows, filtered by first letter
  getSearch       recordings, filtered by showId or free text
  getRecording    resolves one recording to an HLS playlist or a progressive file
  getLivestreams  every live station RTV broadcasts, radio and TV together
  getLive/<id>    resolves one station to a signed HLS URL (token expires)

Media mapping (verified against the live API):
  shows:      mediaType is 'tv', 'radio' or 'mixed'
  recordings: mediaType is 'video' or 'audio'
"""

import json
import sys
import urllib.parse
import urllib.request

import xbmc
import xbmcgui
import xbmcplugin
import xbmcaddon

API_ROOT = 'https://api.rtvslo.si/ava'
DEFAULT_CLIENT_ID = '82013fb3a531d5414f478747c1aca622'
USER_AGENT = 'Mozilla/5.0 (X11; Linux aarch64) Kodi/21.0'

ADDON = xbmcaddon.Addon()
ADDON_ID = ADDON.getAddonInfo('id')
IS_AUDIO = 'audio.rtvslo' in ADDON_ID
MEDIA_TYPE = 'audio' if IS_AUDIO else 'video'
CLIENT_ID = (ADDON.getSetting('client_id') or '').strip() or DEFAULT_CLIENT_ID
INFO_TYPE = 'music' if IS_AUDIO else 'video'
SHOW_TYPES = ('radio', 'mixed') if IS_AUDIO else ('tv', 'mixed')
CONTENT = 'songs' if IS_AUDIO else 'episodes'

PAGE_FETCH = 50

ADDON_HANDLE = int(sys.argv[1])
BASE_URL = sys.argv[0]
PARAMS = dict(urllib.parse.parse_qsl(sys.argv[2][1:]))

LETTERS = ['A', 'B', 'C', '\u010c', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L',
           'M', 'N', 'O', 'P', 'R', 'S', '\u0160', 'T', 'U', 'V', 'Z', '\u017d', '0']

# Main channels first; anything not listed here sorts alphabetically after them.
LIVE_PRIORITY = [
    'tv.slo1', 'tv.slo2', 'tv.slo3', 'tv.mmctv', 'tv.mmctv2', 'tv.mb1', 'tv.kp1',
    'ra.a1', 'ra.val202', 'ra.ars', 'ra.kp', 'ra.capo', 'ra.mb1', 'ra.mmr',
    'ra.rsi', 'ra.raz', 'ra.sport202', 'ra.ukr',
]


def log(message, level=xbmc.LOGINFO):
    xbmc.log('[%s] %s' % (ADDON_ID, message), level)


def notify(heading, message):
    xbmcgui.Dialog().notification(heading, message, xbmcgui.NOTIFICATION_ERROR, 5000)


def api_get(endpoint, params=None):
    query = {'client_id': CLIENT_ID}
    if params:
        query.update(params)
    url = '%s/%s?%s' % (API_ROOT, endpoint, urllib.parse.urlencode(query))
    log('GET %s' % url)
    request = urllib.request.Request(url, headers={
        'User-Agent': USER_AGENT,
        'Accept': 'application/json',
    })
    with urllib.request.urlopen(request, timeout=20) as response:
        payload = json.loads(response.read().decode('utf-8', 'replace'))
    return payload.get('response') or {}


def build_url(**kwargs):
    return BASE_URL + '?' + urllib.parse.urlencode(kwargs)


def pick_thumb(obj):
    """thumbnail_sec is a dict for shows but a plain URL string for recordings."""
    candidate = obj.get('thumbnail_sec')
    if isinstance(candidate, str) and candidate:
        return candidate
    if isinstance(candidate, dict):
        for key in ('thumb', 'wide2', 'fp2', 'show', 'wide1'):
            if candidate.get(key):
                return candidate[key]
    thumbs = obj.get('media_thumbnails')
    if isinstance(thumbs, list):
        for entry in thumbs:
            if isinstance(entry, dict):
                for key in ('thumbnail', 'thumb', 'url'):
                    if entry.get(key):
                        return entry[key]
    return obj.get('showThumbnail') or ''


def parse_duration(recording):
    for key in ('duration', 'length'):
        try:
            return int(recording.get(key))
        except (TypeError, ValueError):
            continue
    return 0


def add_item(label, url, is_folder, art=None, info=None, playable=False):
    item = xbmcgui.ListItem(label=label)
    if art:
        item.setArt(art)
    if info:
        item.setInfo(INFO_TYPE, info)
    if playable:
        item.setProperty('IsPlayable', 'true')
    xbmcplugin.addDirectoryItem(ADDON_HANDLE, url, item, is_folder)


def recording_info(recording):
    title = recording.get('title') or ''
    date = (recording.get('broadcastDate') or recording.get('date') or '')[:10]
    if IS_AUDIO:
        return title, {
            'title': title,
            'artist': recording.get('showName') or '',
            'album': recording.get('showName') or '',
            'duration': parse_duration(recording),
            'date': date,
        }
    return title, {
        'title': title,
        'plot': recording.get('description') or recording.get('showDescription') or '',
        'tvshowtitle': recording.get('showName') or '',
        'duration': parse_duration(recording),
        'date': date,
        'mediatype': 'video',
    }


def add_recordings(recordings):
    """Add only recordings matching this addon's media type."""
    added = 0
    for recording in recordings:
        if recording.get('mediaType') != MEDIA_TYPE:
            continue
        title, info = recording_info(recording)
        date = info.get('date') or ''
        label = '%s  [%s]' % (title, date) if date else title
        thumb = pick_thumb(recording)
        add_item(label,
                 build_url(mode='play', id=recording.get('id', '')),
                 False,
                 art={'thumb': thumb, 'icon': thumb},
                 info=info,
                 playable=True)
        added += 1
    return added


def root_menu():
    xbmcplugin.setContent(ADDON_HANDLE, CONTENT)
    latest_label = 'Najnovejše radijske oddaje' if IS_AUDIO else 'Najnovejše v arhivu'
    shows_label = 'Radijske oddaje A-Ž' if IS_AUDIO else 'Oddaje A-Ž'
    add_item('V živo', build_url(mode='live'), True)
    add_item(latest_label, build_url(mode='latest', page=0), True)
    add_item(shows_label, build_url(mode='letters'), True)
    add_item('Iskanje', build_url(mode='search'), True)
    xbmcplugin.endOfDirectory(ADDON_HANDLE, cacheToDisc=False)


def list_letters():
    for letter in LETTERS:
        add_item(letter, build_url(mode='shows', letter=letter), True)
    xbmcplugin.endOfDirectory(ADDON_HANDLE)


def list_shows(letter):
    xbmcplugin.setContent(ADDON_HANDLE, CONTENT)
    try:
        response = api_get('getShowsSearch', {
            'sort': 'title',
            'order': 'asc',
            'pageNumber': 0,
            'pageSize': 200,
            'hidden': 0,
            'start': letter,
        })
    except Exception as exc:
        log('getShowsSearch failed: %s' % exc, xbmc.LOGERROR)
        notify('RTV Slovenija', 'Napaka pri branju seznama oddaj.')
        xbmcplugin.endOfDirectory(ADDON_HANDLE, succeeded=False)
        return

    shows = response.get('response') or []
    kept = 0
    for show in shows:
        if show.get('mediaType') not in SHOW_TYPES:
            continue
        title = show.get('title') or ''
        thumb = pick_thumb(show)
        if IS_AUDIO:
            info = {'title': title, 'artist': ' / '.join(show.get('unit') or []),
                    'album': ' / '.join(show.get('unit') or [])}
        else:
            info = {'title': title, 'plot': ' / '.join(show.get('unit') or []),
                    'mediatype': 'tvshow'}
        add_item(title,
                 build_url(mode='episodes', show_id=show.get('id', ''), page=0),
                 True,
                 art={'thumb': thumb, 'icon': thumb, 'poster': thumb},
                 info=info)
        kept += 1
    log('letter %s -> %d of %d shows match %s' % (letter, kept, len(shows), MEDIA_TYPE))
    xbmcplugin.endOfDirectory(ADDON_HANDLE)


def list_episodes(show_id, page):
    xbmcplugin.setContent(ADDON_HANDLE, CONTENT)
    if not show_id:
        xbmcplugin.endOfDirectory(ADDON_HANDLE, succeeded=False)
        return
    try:
        response = api_get('getSearch', {
            'q': '',
            'showId': show_id,
            'sort': 'date',
            'order': 'desc',
            'pageSize': PAGE_FETCH,
            'pageNumber': page,
        })
    except Exception as exc:
        log('getSearch(showId=%s) failed: %s' % (show_id, exc), xbmc.LOGERROR)
        notify('RTV Slovenija', 'Napaka pri branju oddaj.')
        xbmcplugin.endOfDirectory(ADDON_HANDLE, succeeded=False)
        return

    recordings = response.get('recordings') or []
    added = add_recordings(recordings)
    log('show %s page %d -> %d added of %d' % (show_id, page, added, len(recordings)))
    if len(recordings) >= PAGE_FETCH:
        add_item('Naslednja stran >>',
                 build_url(mode='episodes', show_id=show_id, page=page + 1),
                 True)
    xbmcplugin.endOfDirectory(ADDON_HANDLE)


def search_params(query, page):
    return {
        'q': query,
        'showTypeId': '',
        'sort': 'date',
        'order': 'desc',
        'pageSize': PAGE_FETCH,
        'pageNumber': page,
        'source': '',
        'hearingAid': 0,
        'clip': 'show',
        'from': '2007-01-01',
        'to': '',
        'WPId': '',
        'zkp': 0,
    }


def list_latest(page):
    xbmcplugin.setContent(ADDON_HANDLE, CONTENT)
    try:
        response = api_get('getSearch', search_params('', page))
    except Exception as exc:
        log('getSearch(latest) failed: %s' % exc, xbmc.LOGERROR)
        notify('RTV Slovenija', 'Napaka pri branju arhiva.')
        xbmcplugin.endOfDirectory(ADDON_HANDLE, succeeded=False)
        return

    recordings = response.get('recordings') or []
    added = add_recordings(recordings)
    log('latest page %d -> %d added of %d' % (page, added, len(recordings)))
    if len(recordings) >= PAGE_FETCH:
        add_item('Naslednja stran >>', build_url(mode='latest', page=page + 1), True)
    xbmcplugin.endOfDirectory(ADDON_HANDLE)


def search_menu():
    keyboard = xbmc.Keyboard('', 'Iskanje po arhivu')
    keyboard.doModal()
    if not keyboard.isConfirmed():
        xbmcplugin.endOfDirectory(ADDON_HANDLE, succeeded=False)
        return
    query = keyboard.getText().strip()
    if not query:
        xbmcplugin.endOfDirectory(ADDON_HANDLE, succeeded=False)
        return
    search_results(query, 0)


def search_results(query, page):
    xbmcplugin.setContent(ADDON_HANDLE, CONTENT)
    try:
        response = api_get('getSearch', search_params(query, page))
    except Exception as exc:
        log('getSearch(%r) failed: %s' % (query, exc), xbmc.LOGERROR)
        notify('RTV Slovenija', 'Napaka pri iskanju.')
        xbmcplugin.endOfDirectory(ADDON_HANDLE, succeeded=False)
        return

    recordings = response.get('recordings') or []
    added = add_recordings(recordings)
    log('search %r page %d -> %d added of %d' % (query, page, added, len(recordings)))
    if len(recordings) >= PAGE_FETCH:
        add_item('Naslednja stran >>',
                 build_url(mode='search_results', query=query, page=page + 1),
                 True)
    xbmcplugin.endOfDirectory(ADDON_HANDLE)


def resolve_stream(response):
    """Return (url, mime) for a recording.

    Video recordings carry addaptiveMedia with an HLS playlist. Audio (radio)
    recordings have no addaptiveMedia at all - their URL has to be assembled
    from mediaFiles[].streamers.http plus mediaFiles[].filename.
    """
    media = response.get('addaptiveMedia') or {}
    url = media.get('hls_sec') or media.get('hls')
    if url:
        return url, 'application/vnd.apple.mpegurl'

    best = None
    for entry in response.get('mediaFiles') or []:
        streamers = entry.get('streamers') or {}
        base = streamers.get('http') or streamers.get('hls_sec')
        filename = entry.get('filename')
        if not base or not filename:
            continue
        candidate = '%s/%s' % (base.rstrip('/'), filename.lstrip('/'))
        bitrate = entry.get('bitrate') or 0
        if best is None or bitrate > best[0]:
            best = (bitrate, candidate, entry)

    if best is None:
        return None, None

    entry = best[2]
    if str(entry.get('mediaType', '')).upper() == 'MP3':
        return best[1], 'audio/mpeg'
    return best[1], 'video/mp4'


def play(recording_id):
    if not recording_id:
        xbmcplugin.setResolvedUrl(ADDON_HANDLE, False, xbmcgui.ListItem())
        return
    try:
        response = api_get('getRecording/%s' % recording_id)
    except Exception as exc:
        log('getRecording(%s) failed: %s' % (recording_id, exc), xbmc.LOGERROR)
        notify('RTV Slovenija', 'Predvajanje ni mogoče (napaka API).')
        xbmcplugin.setResolvedUrl(ADDON_HANDLE, False, xbmcgui.ListItem())
        return

    stream_url, mime_type = resolve_stream(response)

    if not stream_url:
        log('no playable stream for %s' % recording_id, xbmc.LOGERROR)
        notify('RTV Slovenija', 'Za ta posnetek ni najdene poti.')
        xbmcplugin.setResolvedUrl(ADDON_HANDLE, False, xbmcgui.ListItem())
        return

    log('playing %s -> %s' % (recording_id, stream_url))
    item = xbmcgui.ListItem(path=stream_url)
    item.setMimeType(mime_type)
    item.setContentLookup(False)
    xbmcplugin.setResolvedUrl(ADDON_HANDLE, True, item)


def natural_key(text):
    """Split text so 'MMC 2' sorts before 'MMC 11' instead of after it."""
    parts = []
    digits = ''
    for char in text:
        if char.isdigit():
            digits += char
            continue
        if digits:
            parts.append((1, int(digits), ''))
            digits = ''
        parts.append((0, 0, char.lower()))
    if digits:
        parts.append((1, int(digits), ''))
    return parts


def live_sort_key(station_id, station):
    try:
        index = LIVE_PRIORITY.index(station_id)
    except ValueError:
        index = len(LIVE_PRIORITY)
    return (index, natural_key(station.get('title') or ''))


def list_live():
    """List the live stations of this addon's media type.

    getLivestreams returns every station RTV broadcasts, radio and TV in one
    dictionary, so each addon keeps only its own half. Monitoring feeds (ids
    ending in _monit) are duplicates of the main station and are skipped.
    """
    xbmcplugin.setContent(ADDON_HANDLE, CONTENT)
    try:
        response = api_get('getLivestreams')
    except Exception as exc:
        log('getLivestreams failed: %s' % exc, xbmc.LOGERROR)
        notify('RTV Slovenija', 'Napaka pri branju seznama prenosov v živo.')
        xbmcplugin.endOfDirectory(ADDON_HANDLE, succeeded=False)
        return

    stations = []
    for station_id, station in (response or {}).items():
        if not isinstance(station, dict):
            continue
        if station.get('mediaType') != MEDIA_TYPE:
            continue
        if station_id.endswith('_monit'):
            continue
        stations.append((station_id, station))

    stations.sort(key=lambda pair: live_sort_key(pair[0], pair[1]))

    for station_id, station in stations:
        title = station.get('title') or station_id
        thumb = station.get('thumbnail') or ''
        if IS_AUDIO:
            info = {'title': title, 'artist': title}
        else:
            info = {'title': title, 'plot': 'Prenos v živo', 'mediatype': 'video'}
        add_item(title,
                 build_url(mode='play_live', id=station_id),
                 False,
                 art={'thumb': thumb, 'icon': thumb},
                 info=info,
                 playable=True)

    log('live: %d %s stations' % (len(stations), MEDIA_TYPE))
    xbmcplugin.endOfDirectory(ADDON_HANDLE)


def play_live(station_id):
    """Resolve one station at play time.

    The stream URL carries a signed hdnts token with an expiry, so it has to
    be fetched on every playback instead of being cached in the listing.
    """
    if not station_id:
        xbmcplugin.setResolvedUrl(ADDON_HANDLE, False, xbmcgui.ListItem())
        return
    try:
        response = api_get('getLive/%s' % station_id)
    except Exception as exc:
        log('getLive(%s) failed: %s' % (station_id, exc), xbmc.LOGERROR)
        notify('RTV Slovenija', 'Predvajanje prenosa ni mogoče.')
        xbmcplugin.setResolvedUrl(ADDON_HANDLE, False, xbmcgui.ListItem())
        return

    files = (response or {}).get('mediaFiles') or []
    matching = [entry for entry in files if entry.get('mediaType') == MEDIA_TYPE]
    chosen = (matching or files)[0] if files else None

    stream_url = None
    if chosen:
        streamer = chosen.get('streamer')
        filename = chosen.get('file')
        if streamer and filename:
            stream_url = '%s/%s' % (streamer.rstrip('/'), filename.lstrip('/'))

    if not stream_url:
        log('no live stream for %s' % station_id, xbmc.LOGERROR)
        notify('RTV Slovenija', 'Za ta prenos ni najdene poti.')
        xbmcplugin.setResolvedUrl(ADDON_HANDLE, False, xbmcgui.ListItem())
        return

    log('live %s -> %s' % (station_id, stream_url))
    item = xbmcgui.ListItem(path=stream_url)
    item.setMimeType('application/vnd.apple.mpegurl')
    item.setContentLookup(False)
    xbmcplugin.setResolvedUrl(ADDON_HANDLE, True, item)


def route():
    mode = PARAMS.get('mode', 'root')
    if mode == 'root':
        root_menu()
    elif mode == 'letters':
        list_letters()
    elif mode == 'shows':
        list_shows(PARAMS.get('letter', 'A'))
    elif mode == 'episodes':
        list_episodes(PARAMS.get('show_id', ''), int(PARAMS.get('page', '0')))
    elif mode == 'latest':
        list_latest(int(PARAMS.get('page', '0')))
    elif mode == 'search':
        search_menu()
    elif mode == 'search_results':
        search_results(PARAMS.get('query', ''), int(PARAMS.get('page', '0')))
    elif mode == 'live':
        list_live()
    elif mode == 'play_live':
        play_live(PARAMS.get('id', ''))
    elif mode == 'play':
        play(PARAMS.get('id', ''))
    else:
        log('unknown mode %r' % mode, xbmc.LOGERROR)
        xbmcplugin.endOfDirectory(ADDON_HANDLE, succeeded=False)


if __name__ == '__main__':
    route()
