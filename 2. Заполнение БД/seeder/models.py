from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(slots=True)
class RemixDraft:
    raw_title: str
    new_author: str
    remix_title: str
    track: str
    original_artist: str
    remixer: str
    resinger: str
    source: str
    source_url: str | None = None
    album_title: str | None = None
    album_year: int | None = None
    country: str | None = None
    genre: str | None = None
    tags: tuple[str, ...] = field(default_factory=tuple)


@dataclass(slots=True)
class OriginalInfo:
    artist: str
    title: str
    album: str | None = None
    year: int | None = None
    country: str | None = None
    genre: str | None = None


@dataclass(slots=True)
class SingerRow:
    name: str
    age: int | None
    genre: str | None
    country: str | None


@dataclass(slots=True)
class AlbumRow:
    title: str
    year: int


@dataclass(slots=True)
class UserRow:
    name: str
    pass_hash: str
    role: str


@dataclass(slots=True)
class RemixerRow:
    name: str
    age: int | None
    registered_at: datetime
    favorite_singer_idx: int | None


@dataclass(slots=True)
class RemixRow:
    new_author: str
    title: str
    source_url: str | None
    remixer_idx: int
    original_singer_idx: int
    resinger_idx: int
    album_idx: int | None


@dataclass(slots=True)
class TagRow:
    label: str
    created_at: datetime
    creator_idx: int


@dataclass(slots=True)
class PlaylistRow:
    title: str
    created_at: datetime
    is_public: bool
    user_idx: int


@dataclass(slots=True)
class ViewRow:
    viewed_at: datetime
    user_idx: int
    remix_idx: int


@dataclass(slots=True)
class LikeRow:
    created_at: datetime
    user_idx: int
    remix_idx: int


@dataclass(slots=True)
class CommentRow:
    text: str
    created_at: datetime
    user_idx: int
    remix_idx: int
    parent_idx: int | None


@dataclass(slots=True)
class ChartRow:
    remix_idx: int
    place: int
    views: int


@dataclass(slots=True)
class Dataset:
    singers: list[SingerRow] = field(default_factory=list)
    albums: list[AlbumRow] = field(default_factory=list)
    users: list[UserRow] = field(default_factory=list)
    remixers: list[RemixerRow] = field(default_factory=list)
    remixes: list[RemixRow] = field(default_factory=list)
    tags: list[TagRow] = field(default_factory=list)
    playlists: list[PlaylistRow] = field(default_factory=list)
    playlist_remix: list[tuple[int, int]] = field(default_factory=list)
    remix_tag: list[tuple[int, int]] = field(default_factory=list)
    views: list[ViewRow] = field(default_factory=list)
    likes: list[LikeRow] = field(default_factory=list)
    comments: list[CommentRow] = field(default_factory=list)
    chart: list[ChartRow] = field(default_factory=list)

    def counts(self) -> dict[str, int]:
        return {
            "singers": len(self.singers),
            "albums": len(self.albums),
            "users": len(self.users),
            "remixers": len(self.remixers),
            "remixes": len(self.remixes),
            "tags": len(self.tags),
            "playlists": len(self.playlists),
            "playlist_remix": len(self.playlist_remix),
            "remix_tag": len(self.remix_tag),
            "views": len(self.views),
            "likes": len(self.likes),
            "comments": len(self.comments),
            "chart": len(self.chart),
        }
