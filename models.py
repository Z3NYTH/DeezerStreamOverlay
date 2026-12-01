from dataclasses import dataclass, asdict

@dataclass(frozen=True)
class Track:
    title: str
    artist: str
    album: str = ""

    def to_dict(self) -> dict:
        return asdict(self)