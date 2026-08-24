"""
Toolbelt MCP Server
--------------------
A small, self-contained MCP server that bundles a handful of everyday text
and security utilities behind the Model Context Protocol:

  - generate_password   : create a random password
  - check_password_strength : score a password and explain why
  - text_stats          : word/char/sentence counts + reading time
  - convert_case        : upper / lower / title / snake_case / camelCase
  - random_quote        : a short motivational quote (optionally by category)

No API keys, no network calls, no external services required — everything
runs locally, which makes it a good first MCP server to build, run, and
deploy.

Run locally with the MCP Inspector:
    mcp dev server.py

Run as a plain stdio server (what Claude Desktop / other MCP clients use):
    python server.py
"""

import os
import random
import re
import string

from mcp.server.fastmcp import FastMCP

# When Smithery (or any container host) runs this server, it sets PORT and
# expects an HTTP server. When run locally by Claude Desktop / the MCP
# Inspector, it's launched as a plain stdio subprocess and PORT is unset.
_port = os.environ.get("PORT")
mcp = FastMCP(
    "toolbelt", 
    host="0.0.0.0", 
    port=int(_port) if _port else 8000,
    stateless_http=True
)


# ---------------------------------------------------------------------------
# Tool 1: Password generator
# ---------------------------------------------------------------------------
@mcp.tool()
def generate_password(length: int = 16, use_symbols: bool = True) -> str:
    """Generate a random, cryptographically-reasonable password.

    Args:
        length: Desired password length (must be between 8 and 128).
        use_symbols: Whether to include punctuation symbols in the password.
    """
    if length < 8 or length > 128:
        raise ValueError("length must be between 8 and 128")

    alphabet = string.ascii_letters + string.digits
    if use_symbols:
        alphabet += "!@#$%^&*()-_=+"

    rng = random.SystemRandom()
    return "".join(rng.choice(alphabet) for _ in range(length))


# ---------------------------------------------------------------------------
# Tool 2: Password strength checker
# ---------------------------------------------------------------------------
@mcp.tool()
def check_password_strength(password: str) -> dict:
    """Score a password's strength and explain what's missing.

    Args:
        password: The password to evaluate.
    """
    checks = {
        "length_ok (12+ chars)": len(password) >= 12,
        "has_lowercase": bool(re.search(r"[a-z]", password)),
        "has_uppercase": bool(re.search(r"[A-Z]", password)),
        "has_digit": bool(re.search(r"\d", password)),
        "has_symbol": bool(re.search(r"[^\w\s]", password)),
    }
    score = sum(checks.values())
    label = ["very weak", "weak", "fair", "good", "strong", "very strong"][score]

    missing = [name for name, passed in checks.items() if not passed]

    return {
        "score": f"{score}/5",
        "strength": label,
        "checks": checks,
        "suggestions": missing or ["Looks solid — no changes needed."],
    }


# ---------------------------------------------------------------------------
# Tool 3: Text stats
# ---------------------------------------------------------------------------
@mcp.tool()
def text_stats(text: str) -> dict:
    """Compute basic statistics about a piece of text.

    Args:
        text: The text to analyze.
    """
    words = text.split()
    sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    reading_time_seconds = round(len(words) / 200 * 60)  # ~200 wpm

    return {
        "word_count": len(words),
        "character_count": len(text),
        "character_count_no_spaces": len(text.replace(" ", "")),
        "sentence_count": len(sentences),
        "estimated_reading_time": f"{reading_time_seconds} sec",
    }


# ---------------------------------------------------------------------------
# Tool 4: Case converter
# ---------------------------------------------------------------------------
@mcp.tool()
def convert_case(text: str, case_type: str) -> str:
    """Convert text between common casing styles.

    Args:
        text: The text to convert.
        case_type: One of "upper", "lower", "title", "snake", "camel".
    """
    case_type = case_type.lower().strip()
    words = re.findall(r"[A-Za-z0-9]+", text)

    if case_type == "upper":
        return text.upper()
    if case_type == "lower":
        return text.lower()
    if case_type == "title":
        return text.title()
    if case_type == "snake":
        return "_".join(w.lower() for w in words)
    if case_type == "camel":
        if not words:
            return ""
        return words[0].lower() + "".join(w.capitalize() for w in words[1:])

    raise ValueError('case_type must be one of: "upper", "lower", "title", "snake", "camel"')


# ---------------------------------------------------------------------------
# Tool 5: Random quote
# ---------------------------------------------------------------------------
QUOTES = {
    "motivation": [
        "Small steps every day beat big plans that never start.",
        "Discipline is choosing between what you want now and what you want most.",
        "Done is better than perfect, but shipped is better than either.",
    ],
    "programming": [
        "There are only two hard things in computer science: cache invalidation and naming things.",
        "First, solve the problem. Then, write the code.",
        "Simplicity is prerequisite for reliability.",
    ],
    "life": [
        "The best time to plant a tree was 20 years ago. The second best time is now.",
        "Worry less about being right, more about being kind.",
        "Progress, not perfection.",
    ],
}


@mcp.tool()
def random_quote(category: str = "any") -> dict:
    """Return a random short quote, optionally filtered by category.

    Args:
        category: One of "motivation", "programming", "life", or "any".
    """
    category = category.lower().strip()
    if category == "any":
        pool_category = random.choice(list(QUOTES.keys()))
    elif category in QUOTES:
        pool_category = category
    else:
        raise ValueError(f"category must be one of: any, {', '.join(QUOTES)}")

    quote = random.choice(QUOTES[pool_category])
    return {"category": pool_category, "quote": quote}


if __name__ == "__main__":
    if _port:
        # Hosted / containerized: speak streamable HTTP on 0.0.0.0:$PORT.
        mcp.run(transport="streamable-http")
    else:
        # Local: speak stdio, the transport Claude Desktop and `mcp dev` use.
        mcp.run(transport="stdio")
