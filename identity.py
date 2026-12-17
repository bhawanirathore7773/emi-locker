"""Opt-in lab authentication. No device management or hardware identity claims."""
import base64, binascii
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from pydantic import BaseModel, Field, ConfigDict
from typing import Literal

class EnrollmentProof(BaseModel):
    model_config = ConfigDict(extra='forbid')
    public_key: str = Field(min_length=1, max_length=256)
    signature: str = Field(min_length=1, max_length=160)

class ChallengeRequest(BaseModel):
    model_config = ConfigDict(extra='forbid')
    device: str = Field(pattern=r'^[a-f0-9]{24}$')
    purpose: Literal['renew','disconnect']

class ChallengeProof(ChallengeRequest):
    nonce: str = Field(pattern=r'^[A-Za-z0-9_-]{43}$')
    signature: str = Field(min_length=1, max_length=160)

def public_key(encoded):
    raw = base64.b64decode(encoded, validate=True)
    key = serialization.load_der_public_key(raw)
    if not isinstance(key, ec.EllipticCurvePublicKey) or not isinstance(key.curve, ec.SECP256R1):
        raise ValueError('P-256 only')
    return key

def message(purpose, subject, nonce=''):
    return f'EMI-LAB-IDENTITY-V1\n{purpose}\n{subject}\n{nonce}'.encode('ascii')

def verify(encoded, signature, payload):
    try:
        key = public_key(encoded)
        key.verify(base64.b64decode(signature, validate=True), payload, ec.ECDSA(hashes.SHA256()))
        return True
    except (ValueError, TypeError, binascii.Error, InvalidSignature):
        return False
