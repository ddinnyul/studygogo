"""
Web Push에 필요한 VAPID 키 쌍(공개키/개인키)을 생성하는 스크립트.

사용법:
    python generate_vapid_keys.py

실행하면 출력되는 두 줄을 그대로 환경변수로 등록하면 된다. 예:
    export VAPID_PUBLIC_KEY="..."
    export VAPID_PRIVATE_KEY="..."

(윈도우 PowerShell이라면 $env:VAPID_PUBLIC_KEY="..." 형식으로 등록)

키는 서버당 딱 한 번만 생성하면 되고, 이후 계속 재사용한다.
(다시 생성하면 이전에 구독한 사용자들에게는 더 이상 알림을 보낼 수 없게 되므로 주의)
"""
import base64

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def generate_vapid_keys():
    private_key = ec.generate_private_key(ec.SECP256R1())
    public_key = private_key.public_key()

    # 공개키: 브라우저가 요구하는 "압축되지 않은 EC 포인트" 형식(0x04 + X + Y)
    public_bytes = public_key.public_bytes(
        encoding=serialization.Encoding.X962,
        format=serialization.PublicFormat.UncompressedPoint,
    )

    # 개인키: 32바이트 raw scalar 값
    private_value = private_key.private_numbers().private_value
    private_bytes = private_value.to_bytes(32, byteorder="big")

    return _b64url(public_bytes), _b64url(private_bytes)


if __name__ == "__main__":
    public_key, private_key = generate_vapid_keys()
    print("아래 두 값을 환경변수로 등록하세요 (한 번만 생성하면 됩니다):\n")
    print(f"VAPID_PUBLIC_KEY={public_key}")
    print(f"VAPID_PRIVATE_KEY={private_key}")
