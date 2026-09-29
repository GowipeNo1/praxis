"""
ChunkCompilerRegistry — registers language-specific CompilerProviders.
Includes a default TextCompiler fallback.
"""
from __future__ import annotations

from typing import Dict, List, Optional

from praxis.compiler.compiler import CompilerProvider
from praxis.errors import CompilerNotFoundError


class ChunkCompilerRegistry:
    def __init__(self) -> None:
        self._compilers: Dict[str, CompilerProvider] = {}
        self._default: Optional[CompilerProvider] = None

    def register(self, compiler: CompilerProvider, *, default: bool = False) -> None:
        """Register a compiler provider."""
        for lang in compiler.supported_languages:
            if lang in self._compilers and self._compilers[lang].compiler_name != compiler.compiler_name:
                raise ValueError(
                    f"Language \'{lang}\' is already registered to compiler "
                    f"\'{self._compilers[lang].compiler_name}\'."
                )
            self._compilers[lang] = compiler
        if default:
            self._default = compiler

    def resolve(self, language: str) -> CompilerProvider:
        """Resolve compiler by language, falling back to default."""
        if language in self._compilers:
            return self._compilers[language]
        if self._default is not None:
            return self._default
        raise CompilerNotFoundError(
            f"No compiler registered for language \'{language}\' and no default is set."
        )

    def list(self) -> List[str]:
        return sorted(self._compilers)

    def default(self) -> Optional[CompilerProvider]:
        return self._default


def build_default_registry(repo_root=None) -> ChunkCompilerRegistry:
    """Return a registry loaded with all standard compiler providers.

    Python always compiles via SourceCompiler (stdlib `ast`). If the optional
    TreeSitterCompiler is available (`praxis-core[code]`), it takes the non-Python
    languages it has grammars for; otherwise SourceCompiler keeps them (regex).

    `repo_root` (S-G2) is the local checkout being compiled: its manifests are
    scanned once so bare imports declared in-repo resolve internally instead of
    falling to `external`. Omit it and resolution is exactly S-G1's."""
    from praxis.compiler.providers.text import TextCompiler
    from praxis.compiler.providers.markdown import MarkdownCompiler
    from praxis.compiler.providers.source import SourceCompiler, _DEFAULT_LANGS
    from praxis.compiler.providers.json import JsonCompiler
    from praxis.compiler.providers.yaml import YamlCompiler
    from praxis.compiler.providers.conversation import ConversationCompiler

    registry = ChunkCompilerRegistry()
    registry.register(TextCompiler(), default=True)
    registry.register(MarkdownCompiler())
    registry.register(ConversationCompiler())

    try:
        from praxis.compiler.extractors.package_map import build_package_map
        from praxis.compiler.providers.tree_sitter import TreeSitterCompiler
        ts = TreeSitterCompiler(
            package_map=build_package_map(repo_root) if repo_root else None)
    except ImportError:
        ts = None

    if ts is not None and ts.supported_languages:
        registry.register(SourceCompiler(languages=_DEFAULT_LANGS - ts.supported_languages))
        registry.register(ts)
    else:
        registry.register(SourceCompiler())

    registry.register(JsonCompiler())
    registry.register(YamlCompiler())
    return registry
