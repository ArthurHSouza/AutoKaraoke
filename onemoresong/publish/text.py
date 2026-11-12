"""Textos para publicar no YouTube: título, descrição (português e inglês), hashtags e tags.

Tudo é montado a partir da música e da banda. O texto da descrição é o modelo combinado com o
dono do canal; mudar aqui muda todos os vídeos novos.
"""

from __future__ import annotations

import unicodedata

CHANNEL = "One More Song - Karaoke"
TITLE_MAX = 100          # limite do YouTube para o título
TAGS_MAX = 500           # limite do YouTube para o total das tags
SEPARATOR = "-" * 40

DESCRIPTION = """{channel}

Prepare a voz e venha cantar! Neste vídeo, você encontra a versão karaokê de {song}, originalmente interpretada por {artist}. Aproveite para cantar junto, praticar ou se divertir com sua música favorita!

Música: {song}
Artista original: {artist}

AVISO SOBRE DIREITOS AUTORAIS:

Este é um conteúdo independente, criado por fãs e sem qualquer vínculo oficial com os artistas, gravadoras ou detentores dos direitos da obra. Todos os direitos autorais relacionados à composição e à gravação original pertencem aos seus respectivos proprietários. Este canal não reivindica a propriedade dessas obras.

A monetização, quando aplicável, poderá estar sujeita às políticas de direitos autorais do YouTube, incluindo a destinação de eventuais receitas aos respectivos titulares dos direitos.

Se você gostou, deixe seu like, inscreva-se no canal e compartilhe! Afinal, sempre cabe mais uma música.

{separator}

{channel}

Get ready to sing! In this video, enjoy the karaoke version of {song}, originally performed by {artist}. Sing along, practice your vocals, and have fun with your favorite music!

Song: {song}
Original Artist: {artist}

COPYRIGHT DISCLAIMER:

This is independent, fan-made content and is not officially affiliated with or endorsed by the original artists, record labels, or copyright holders. All copyrights related to the original composition and recording belong to their respective owners. This channel does not claim ownership of these works.

Monetization, where applicable, may be subject to YouTube's copyright policies, including the allocation of any advertising revenue to the respective copyright holders.

If you enjoyed it, leave a like, subscribe to the channel, and share it with others! There's always room for one more song.

{hashtags}
"""


def hashtag(text: str) -> str:
    """Hashtag sem o "#": só letras e números sem acento, cada palavra começando em maiúscula.

    "time stops" -> "TimeStops"; "AC/DC" -> "ACDC"; "Ação & Reação" -> "AcaoReacao"; "🔥" -> "".
    """
    plain = "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))
    words = "".join(c if c.isascii() and c.isalnum() else " " for c in plain).split()
    return "".join(w[0].upper() + w[1:] for w in words)


def build_title(song: str, artist: str) -> str:
    return f"{song.strip()} - {artist.strip()} (Karaoke)"


def title_error(title: str) -> str | None:
    """Motivo para o YouTube recusar o título, ou None se está tudo certo."""
    if not title.strip():
        return "O título está vazio."
    if len(title) > TITLE_MAX:
        return f"O título tem {len(title)} caracteres; o YouTube aceita até {TITLE_MAX}."
    if "<" in title or ">" in title:
        return "O YouTube não aceita os sinais < e > no título."
    return None


def build_description(song: str, artist: str) -> str:
    song, artist = song.strip(), artist.strip()
    tags = ["Karaoke", "OneMoreSong", hashtag(artist), hashtag(song), "KaraokeVersion", "SingAlong"]
    return DESCRIPTION.format(channel=CHANNEL, song=song, artist=artist, separator=SEPARATOR,
                              hashtags=" ".join("#" + t for t in tags if t))


def build_tags(song: str, artist: str) -> list[str]:
    """Palavras de busca, em minúsculas, sem repetir, cortando do fim até caberem no limite."""
    s, a = song.strip().lower(), artist.strip().lower()
    candidates = [f"{s} karaoke", f"{a} karaoke", f"{s} {a} karaoke", f"{s} instrumental",
                  f"{s} letra", f"{s} lyrics", "karaoke", "one more song"]
    tags: list[str] = []
    for tag in candidates:
        if tag.strip() and tag not in tags:
            tags.append(tag)
    while tags and sum(len(t) for t in tags) > TAGS_MAX:
        tags.pop()
    return tags
