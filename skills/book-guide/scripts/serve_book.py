#!/usr/bin/env python3
"""Serve a rendered book-guide directory for browser viewing.

A book-guide is a multi-page deck (a directory of HTML pages plus shared assets), so this serves the
whole directory. It listens on 0.0.0.0 and sends Cache-Control: no-store, so a rebuilt page is never
shown from the browser cache. Python standard library only.

Usage: python3 scripts/serve_book.py <rendered-dir> [port]   (default port 8771)
"""
import functools
import http.server
import socket
import sys
from pathlib import Path


class NoStore(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def log_message(self, *args):
        pass


def lan_address():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(('192.0.2.1', 9))  # 不发包，只为取出本机出口地址
            return s.getsockname()[0]
    except OSError:
        return '127.0.0.1'


def main():
    if len(sys.argv) < 2 or not Path(sys.argv[1]).is_dir():
        sys.exit('用法：python3 scripts/serve_book.py <渲染输出目录> [端口]')
    root = Path(sys.argv[1]).resolve()
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 8771
    handler = functools.partial(NoStore, directory=str(root))
    with http.server.ThreadingHTTPServer(('0.0.0.0', port), handler) as server:
        print(f'Serving {root} on 0.0.0.0:{port}  →  http://{lan_address()}:{port}/index.html  (no-store)')
        server.serve_forever()


if __name__ == '__main__':
    main()
