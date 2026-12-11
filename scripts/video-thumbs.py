#!/usr/bin/env python3
"""Fetch missing local preview images for src/data/videos.json.
Run after adding a video:  python3 scripts/video-thumbs.py"""
import json
import os
import socket
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'public', 'video-thumbs')
_gai = socket.getaddrinfo
socket.getaddrinfo = lambda h, p, f=0, *a, **k: _gai(h, p, socket.AF_INET, *a, **k)


def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    return urllib.request.urlopen(req, timeout=20).read()


def thumb(kind, vid):
    path = os.path.join(OUT, f'{kind}-{vid}.jpg')
    if os.path.exists(path):
        return True
    try:
        if kind == 'yt':
            data = get(f'https://i.ytimg.com/vi/{vid}/hqdefault.jpg')
        elif kind == 'vimeo':
            info = json.loads(get(f'https://vimeo.com/api/oembed.json?width=640&url=https://vimeo.com/{vid}'))
            data = get(info['thumbnail_url'])
        else:
            data = get(f'https://www.dailymotion.com/thumbnail/video/{vid}')
    except Exception:
        return False
    if not data.startswith(b'\xff\xd8'):
        return False
    os.makedirs(OUT, exist_ok=True)
    open(path, 'wb').write(data)
    return True


if __name__ == '__main__':
    d = json.load(open(os.path.join(ROOT, 'src', 'data', 'videos.json')))
    for v in d['videos'] + d['shorts']:
        kind, vid = ('yt', v['yt']) if v.get('yt') else ('vimeo', v['vimeo'])
        if not thumb(kind, vid):
            print('no preview:', kind, vid, v['title'])
