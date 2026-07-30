"""praxis auth — log this machine in to a connector's provider (ADR-0011 §6).

    praxis auth login  --provider atlassian
    praxis auth whoami --provider atlassian
    praxis auth logout --provider atlassian

One command group parameterized by provider, not one module per provider: the
providers are already pure data in `oauth_core`, and a file per provider would
reintroduce exactly the copy-per-provider duplication S-K2 exists to prevent.
ADR-0011 §6 wrote this as `praxis <provider> login`; the deviation and its reason
are recorded in that ADR's Generalization section.

**The raw token dict is never printed, echoed, or logged** (ADR-0011 §security).
`whoami` reports the scope and expiry the provider granted — facts about the
grant, never the credential.
"""
from __future__ import annotations

import typer

from praxis.connectors import oauth_core
from praxis.paths import get_config_dir

app = typer.Typer(help="Log in to a connector's provider (local-only, PKCE).")

# The auth CLI's provider surface. `tests/test_connector_surface.py` fails if
# `oauth_core` ships a provider that is missing here.
PROVIDERS = {"google": "GOOGLE", "atlassian": "ATLASSIAN"}


def _provider(name: str) -> oauth_core.Provider:
    if name not in PROVIDERS:
        typer.echo(
            f"unknown provider {name!r} — known: {', '.join(sorted(PROVIDERS))}", err=True)
        raise typer.Exit(1)
    return getattr(oauth_core, PROVIDERS[name])


@app.command()
def login(provider: str = typer.Option(..., "--provider", help="Provider to log in to.")) -> None:
    """Run the local PKCE consent flow and store the credential at 0600."""
    prov = _provider(provider)
    try:
        oauth_core.login(prov, config_dir=get_config_dir())
    except oauth_core.OAuthError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1)
    # Deliberately reports only the path — printing the token dict would put a
    # live credential in the user's scrollback and shell history.
    typer.echo(f"logged in to {prov.name} -> "
               f"{oauth_core.token_path(prov, config_dir=get_config_dir())}")


@app.command()
def whoami(provider: str = typer.Option(..., "--provider", help="Provider to report on.")) -> None:
    """Report what the stored grant covers — scope and expiry, never the token."""
    prov = _provider(provider)
    try:
        tokens = oauth_core.load_tokens(prov, config_dir=get_config_dir())
    except oauth_core.OAuthError as exc:
        typer.echo(str(exc), err=True)
        raise typer.Exit(1)
    typer.echo(f"{prov.name}: logged in")
    typer.echo(f"  scope    {tokens.get('scope') or '(none reported)'}")
    typer.echo(f"  expires  {tokens.get('expires_in') or '(not reported)'}s after issue")
    typer.echo(f"  refresh  {'yes' if tokens.get('refresh_token') else 'no'}")


@app.command()
def logout(provider: str = typer.Option(..., "--provider", help="Provider to log out of.")) -> None:
    """Revoke at the provider where that is possible, then delete locally."""
    prov = _provider(provider)
    result = oauth_core.logout(prov, config_dir=get_config_dir())
    if not result["local_token_removed"]:
        typer.echo(f"{prov.name}: no stored credential to remove")
        return
    typer.echo(f"{prov.name}: local credential removed")
    if result["revoked_at_provider"]:
        typer.echo("  revoked at the provider")
    elif prov.revoke_url is None:
        typer.echo(f"  NOT revoked at the provider — {prov.name} publishes no revocation "
                   f"endpoint, so any refresh token issued to it stays valid there")
    else:
        typer.echo(f"  NOT revoked at the provider: {result['revoke_error']}")
