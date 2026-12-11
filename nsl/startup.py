"""Installation-local settings and relative example projects in deployment bundles."""
from pathlib import Path
import json

def application_root():return Path(__file__).resolve().parents[1]

def application_settings(root=None):
    from PySide6.QtCore import QSettings
    root=Path(root) if root is not None else application_root()
    if (root/'deployment.json').is_file():return QSettings(str(root/'settings.ini'),QSettings.Format.IniFormat)
    return QSettings('NMR Similarity Lab','Desktop')

def packaged_default_project(root=None):
    root=(Path(root) if root is not None else application_root()).resolve()
    config=root/'deployment.json'
    if not config.is_file():return None
    name=json.loads(config.read_text(encoding='utf-8')).get('default_project','')
    if not name:return None
    relative=Path(name)
    if relative.is_absolute():raise ValueError('Packaged default project must use a relative path.')
    path=(root/relative).resolve()
    if not path.is_relative_to(root):raise ValueError('Packaged default project is outside the application folder.')
    return path if path.is_file() else None

def remember_project(settings,path,root=None):
    root=(Path(root) if root is not None else application_root()).resolve();path=Path(path).resolve()
    stored=path.relative_to(root).as_posix() if (root/'deployment.json').is_file() and path.is_relative_to(root) else str(path)
    settings.setValue('last_project',stored);settings.sync()

def startup_project(settings,root=None):
    root=(Path(root) if root is not None else application_root()).resolve()
    name=settings.value('last_project','')
    if name:
        candidate=Path(name);candidate=candidate if candidate.is_absolute() else root/candidate
        candidate=candidate.resolve()
        # A copied deployment must not silently open the previous installation.
        if candidate.is_file() and (not (root/'deployment.json').is_file() or candidate.is_relative_to(root)):return candidate
    return packaged_default_project(root)
