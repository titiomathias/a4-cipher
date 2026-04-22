from flask import Flask, request, jsonify, render_template
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

from cipher import encode, decode, DEFAULT_ALPHABET

app = Flask(__name__)

limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=["60 per minute"],
    storage_uri="memory://",
)


MAX_MESSAGE_BYTES  = 2_000       # ~2 KB plaintext
MAX_CIPHER_BYTES   = 200_000     # ~200 KB ciphertext (tokens are ~10-20x longer)
MAX_ALPHABET_BYTES = 200         # 100 chars × 2 bytes (ample for any encoding)


def _str_field(data: dict, key: str, default: str = "", max_bytes: int = 0) -> str:
    val = data.get(key, default)
    if not isinstance(val, str):
        raise ValueError(f"Field '{key}' must be a string")
    if max_bytes and len(val.encode()) > max_bytes:
        raise ValueError(
            f"Field '{key}' exceeds size limit ({max_bytes} bytes)"
        )
    return val


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/about")
def about():
    return render_template("a4-cipher-docs.html")


@app.route("/encode", methods=["POST"])
@limiter.limit("30 per minute")
def encode_route():
    data = request.get_json(force=True, silent=True) or {}
    try:
        message  = _str_field(data, "message",  max_bytes=MAX_MESSAGE_BYTES)
        alphabet = _str_field(data, "alphabet", default=DEFAULT_ALPHABET,
                              max_bytes=MAX_ALPHABET_BYTES)
        result = encode(message, alphabet)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify({"ciphertext": result})


@app.route("/decode", methods=["POST"])
@limiter.limit("30 per minute")
def decode_route():
    data = request.get_json(force=True, silent=True) or {}
    try:
        ciphertext = _str_field(data, "ciphertext", max_bytes=MAX_CIPHER_BYTES)
        alphabet   = _str_field(data, "alphabet", default=DEFAULT_ALPHABET,
                                max_bytes=MAX_ALPHABET_BYTES)
        result = decode(ciphertext, alphabet)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    return jsonify({"message": result})


@app.errorhandler(429)
def rate_limit_exceeded(e):
    return jsonify({"error": "Rate limit exceeded. Try again later."}), 429


if __name__ == "__main__":
    app.run(debug=False, port=8080)
