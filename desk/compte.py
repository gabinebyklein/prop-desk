"""« Mon challenge » en direct : sert la page sur http://127.0.0.1:<port> et y ajoute /compte.json,
lu dans le fichier écrit par le pont MT5 (web/telechargements/PropDeskPont.mq5).

Le pont est en lecture seule et ce serveur n'écoute que sur l'ordinateur (127.0.0.1) : l'état du compte
ne part nulle part. Sans ce serveur, la page en ligne accepte le même fichier par glisser-déposer.
"""
from __future__ import annotations

import functools
import glob
import http.server
import os
import sys
from pathlib import Path

NOM = "propdesk_compte.json"
WEB = Path(__file__).resolve().parent.parent / "web"


def chemins_possibles() -> list[str]:
    """Le dossier des fichiers communs de MT5, selon le système."""
    motifs = [
        "~/Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/users/*/AppData/Roaming/MetaQuotes/Terminal/Common/Files",
        "~/.wine/drive_c/users/*/AppData/Roaming/MetaQuotes/Terminal/Common/Files",
        "~/.mt5/drive_c/users/*/AppData/Roaming/MetaQuotes/Terminal/Common/Files",
    ]
    if os.environ.get("APPDATA"):
        motifs.insert(0, os.path.join(os.environ["APPDATA"], "MetaQuotes", "Terminal", "Common", "Files"))
    return [os.path.join(d, NOM) for m in motifs for d in glob.glob(os.path.expanduser(m))]


def trouver(fichier: str | None) -> str | None:
    if fichier:
        return fichier
    existants = [c for c in chemins_possibles() if os.path.exists(c)]
    return max(existants, key=os.path.getmtime) if existants else (chemins_possibles() or [None])[0]


def lire(chemin: str) -> bytes:
    brut = Path(chemin).read_bytes()
    for codage in ("utf-8", "cp1252", "latin-1"):      # MT5 écrit en ANSI (page de code du système)
        try:
            return brut.decode(codage).encode("utf-8")
        except UnicodeDecodeError:
            continue
    return brut


class Page(http.server.SimpleHTTPRequestHandler):
    chemin: str | None = None

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        if self.path.split("?")[0] != "/compte.json":
            return super().do_GET()
        if not self.chemin or not os.path.exists(self.chemin):
            self.send_error(404, "Fichier du pont MT5 introuvable : le programme PropDeskPont tourne-t-il dans MT5 ?")
            return
        corps = lire(self.chemin)
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def log_message(self, *_):
        pass


def servir(port: int = 4430, fichier: str | None = None):
    Page.chemin = trouver(fichier)
    etat = "trouvé" if Page.chemin and os.path.exists(Page.chemin) else "pas encore écrit"
    print(f"Pont MT5 : {Page.chemin or 'dossier MT5 introuvable, passez --fichier'} ({etat})")
    print(f"Mon challenge en direct : http://127.0.0.1:{port}/#monchallenge   (Ctrl+C pour arrêter)")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(Page, directory=str(WEB)))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        sys.exit(0)
