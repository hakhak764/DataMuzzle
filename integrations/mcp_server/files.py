"""File access for the MCP server: only inside the folders the user allowed, and never over an existing file."""
from __future__ import annotations

import os
import re
import stat
import unicodedata
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from pathlib import Path

MAX_BYTES = 1_000_000
_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
_BINARY = getattr(os, "O_BINARY", 0)          # Windows: no newline translation
_NONBLOCK = getattr(os, "O_NONBLOCK", 0)      # opening a named pipe must not hang the server
_DIRECTORY = getattr(os, "O_DIRECTORY", 0)
_BENEATH = os.open in os.supports_dir_fd      # POSIX: open each folder relative to the one before it


class Refused(Exception):
    """The file was not read or written. The message is safe to show: it never quotes the file."""


OUTSIDE = ("That path is outside the folders this server may read. Use a path inside an allowed folder, or ask the user "
           "to allow another folder with --allow-dir.")
NO_FOLDER = "No folder is allowed yet. Ask the user to start the server with --allow-dir and the folder to open."
MISSING = "There is no such file in the allowed folder."
RESTORED = "That file holds real values that were put back, so this server does not open it."
_RESTORED_NAME = re.compile(r"\.restored(?:-\d+)?(?:\.|$)")


def _is_restored(name: str) -> bool:
    return _RESTORED_NAME.search(unicodedata.normalize("NFKC", name).casefold()) is not None


class Folder:
    """One folder the user allowed with --allow-dir."""

    def __init__(self, path: str) -> None:
        self.path = Path(os.path.realpath(os.path.expanduser(path)))
        if not self.path.is_dir():
            raise ValueError(f"--allow-dir: not a folder: {path}")
        if self.path == Path(self.path.anchor):
            raise ValueError("--allow-dir: the whole disk is too much. Name the folder you need.")
        self.fd = os.open(self.path, os.O_RDONLY | _DIRECTORY | _CLOEXEC) if _BENEATH else None


@dataclass(frozen=True)
class TextFile:
    folder: Folder
    relative: Path
    text: str
    linked: bool   # the path that was asked for goes through a link


class Files:
    def __init__(self, folders: list[Folder]) -> None:
        self.folders = folders

    def _locate(self, path: str) -> tuple[Folder, Path, bool]:
        """The allowed folder a path is in, the path inside it with every link followed, and whether there was a link."""
        if not self.folders:
            raise Refused(NO_FOLDER)
        if not path or "\0" in path or len(path) > 4096:
            raise Refused(MISSING)
        asked = Path(os.path.expanduser(path) if re.match(r"~(?:$|[/\\])", path) else path)
        # Windows: looking up \\\\host\\share\\file already contacts that host, so other drives are refused before that.
        if asked.drive and asked.drive.casefold() not in {f.path.drive.casefold() for f in self.folders}:
            raise Refused(OUTSIDE)
        outside, places = False, {}
        for base in self.folders:
            full = base.path / asked   # an absolute path replaces the folder here
            real = Path(os.path.realpath(full))
            folder = next((f for f in self.folders if real.is_relative_to(f.path)), None)
            if folder is None:
                outside = True
            elif os.path.lexists(real):
                places[real] = (folder, real.relative_to(folder.path), Path(os.path.normpath(full)) != real)
        if not places:
            raise Refused(OUTSIDE if outside else MISSING)
        if len(places) > 1:
            raise Refused("More than one allowed folder has a file with that path. Use the full path.")
        (folder, relative, linked), = places.values()
        if _is_restored(relative.name):
            raise Refused(RESTORED)
        return folder, relative, linked

    @contextmanager
    def _open(self, folder: Folder, relative: Path):
        """Yield (parent folder, file) descriptors.

        The path was already resolved, so a link met here appeared after the check: O_NOFOLLOW at every step refuses it.
        """
        fds: list[int] = []
        try:
            if _BENEATH:
                parent = folder.fd
                for part in relative.parts[:-1]:
                    parent = os.open(part, os.O_RDONLY | _DIRECTORY | _NOFOLLOW | _CLOEXEC, dir_fd=parent)
                    fds.append(parent)
                fd = os.open(relative.name, os.O_RDONLY | _NOFOLLOW | _NONBLOCK | _CLOEXEC, dir_fd=parent)
                fds.append(fd)
            else:   # Windows has no dir_fd: open, then check that the path still leads to the same file inside the folder
                if ":" in str(relative):   # alternate data streams
                    raise Refused(OUTSIDE)
                parent, full = None, folder.path / relative
                fd = os.open(full, os.O_RDONLY | _BINARY)
                fds.append(fd)
                if Path(os.path.realpath(full)) != full or not os.path.samestat(os.fstat(fd), os.lstat(full)):
                    raise Refused(OUTSIDE)
            self._not_restored(parent, folder.path / relative.parent, fd)
            yield parent, fd
        finally:
            for fd in fds:
                os.close(fd)

    @staticmethod
    def _not_restored(parent: int | None, parent_path: Path, fd: int) -> None:
        """A disk can know one file by several names (upper case on macOS, a hard link), so compare the files too."""
        here = os.open(".", os.O_RDONLY | _DIRECTORY | _CLOEXEC, dir_fd=parent) if _BENEATH else parent_path
        try:
            for name in filter(_is_restored, os.listdir(here)):
                with suppress(FileNotFoundError):   # the user may be deleting it right now
                    other = os.stat(name, dir_fd=here, follow_symlinks=False) if _BENEATH else os.lstat(parent_path / name)
                    if os.path.samestat(other, os.fstat(fd)):
                        raise Refused(RESTORED)
        finally:
            if _BENEATH:
                os.close(here)

    def read(self, path: str) -> TextFile:
        folder, relative, linked = self._locate(path)
        try:
            with self._open(folder, relative) as (_, fd):
                if not stat.S_ISREG(os.fstat(fd).st_mode):
                    raise Refused("That path is not a regular file.")
                data = b""
                while len(data) <= MAX_BYTES and (chunk := os.read(fd, MAX_BYTES + 1 - len(data))):
                    data += chunk
        except OSError:
            raise Refused("The file could not be opened.") from None
        if len(data) > MAX_BYTES:
            raise Refused(f"The file is larger than {MAX_BYTES // 1000} KB. Ask the user to split it.")
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            text = "\0"
        if "\0" in text or text.lstrip("\ufeff").startswith("{\\rtf"):   # RTF spells Arabic as codes no rule reads
            raise Refused("This is not a UTF-8 text file, so it was not checked. PDF, Word, RTF, Excel and image files are not "
                          "supported. If it is a text or CSV file, ask the user to save it again as UTF-8.")
        return TextFile(folder, relative, text, linked)

    def write_masked_copy(self, source: TextFile, masked: str) -> tuple[Folder, Path]:
        """Write next to the original: clients.csv -> clients.masked.csv, then clients.masked-2.csv, and so on."""
        if source.linked:   # the copy's name would tell the model the real name behind the link
            raise Refused("That path goes through a link. Ask the user for the file's own path in the allowed folder.")
        stem, ext = os.path.splitext(source.relative.name)
        try:
            with self._open(source.folder, source.relative) as (parent, _):
                name = self._create(parent, source.folder.path / source.relative.parent, f"{stem}.masked", ext, masked)
        except OSError:
            raise Refused("The masked copy could not be written.") from None
        return source.folder, source.relative.parent / name

    def write_restored(self, stem: str, text: str) -> tuple[Folder, Path]:
        folder = self.folders[0]
        try:
            return folder, Path(self._create(folder.fd, folder.path, f"{stem}.restored", ".txt", text))
        except OSError:
            raise Refused("The restored file could not be written.") from None

    @staticmethod
    def _create(parent: int | None, parent_path: Path, stem: str, ext: str, text: str) -> str:
        """Create a new file, readable by this user only. Never opens or replaces a file that is already there."""
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | _NOFOLLOW | _CLOEXEC | _BINARY
        for n in range(1, 100):
            name = f"{stem}{'' if n == 1 else f'-{n}'}{ext}"
            try:
                fd = os.open(name, flags, 0o600, dir_fd=parent) if _BENEATH else os.open(parent_path / name, flags, 0o600)
            except FileExistsError:
                continue
            try:
                with os.fdopen(fd, "wb") as f:
                    f.write(text.encode("utf-8"))
            except BaseException:   # disk full, or the call was cancelled: leave no half-written file behind
                os.unlink(name, dir_fd=parent) if _BENEATH else os.unlink(parent_path / name)
                raise
            return name
        raise Refused("There are already 99 copies of this file. Ask the user to remove the old ones.")
