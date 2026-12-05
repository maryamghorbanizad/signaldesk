import base64
from io import BytesIO

import qrcode


def qr_data_uri(token):
    """The QR holds only the random token: no personal data, no guessable id."""
    buffer = BytesIO()
    qrcode.make(token, box_size=8, border=2).save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()
