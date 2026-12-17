"""Fail-closed preflight for a local-only support prototype."""
from pathlib import Path

def validate(env):
    if env.get('SUPPORT_MODE','lab')!='lab': raise ValueError('Production mode unavailable')
    if env.get('SUPPORT_HOST','127.0.0.1') not in ('127.0.0.1','localhost'): raise ValueError('Loopback required')
    if env.get('SUPPORT_REAL_DEVICE_CONTROL','false').lower()!='false': raise ValueError('Real device control unavailable')
    path=Path(env.get('SUPPORT_DB','support-lab.sqlite3'))
    if path.name in ('demo.sqlite3','') or path.suffix!='.sqlite3': raise ValueError('Dedicated support database required')
    return path

def production_gates():
    return {k:'NOT_VERIFIED' for k in ('postgresql_migration','https_termination','external_secret_manager','distributed_rate_limit','independent_security_review','backup_encryption','provider_authorization','privacy_review')}
