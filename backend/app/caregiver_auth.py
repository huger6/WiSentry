"""Validação dos tokens de identidade dos cuidadores emitidos pelo Firebase."""

import os
from threading import Lock

import firebase_admin
from firebase_admin import auth
from firebase_admin.exceptions import FirebaseError
from fastapi import HTTPException
from google.auth.exceptions import DefaultCredentialsError


FIREBASE_PROJECT_ID_ENV = "FIREBASE_PROJECT_ID"
_firebase_app_lock = Lock()


def _get_firebase_app() -> firebase_admin.App:
    project_id = os.environ.get(FIREBASE_PROJECT_ID_ENV)
    if not project_id:
        raise HTTPException(
            status_code=503,
            detail=f"Define a variável {FIREBASE_PROJECT_ID_ENV} no backend.",
        )

    try:
        firebase_app = firebase_admin.get_app()
    except ValueError:
        with _firebase_app_lock:
            try:
                firebase_app = firebase_admin.get_app()
            except ValueError:
                try:
                    firebase_app = firebase_admin.initialize_app(
                        options={"projectId": project_id}
                    )
                except (DefaultCredentialsError, FirebaseError) as error:
                    raise HTTPException(
                        status_code=503,
                        detail="A autenticação Firebase não está configurada no backend.",
                    ) from error

    if firebase_app.project_id != project_id:
        raise HTTPException(
            status_code=503,
            detail="O projeto Firebase configurado não corresponde ao backend.",
        )
    return firebase_app


def verify_firebase_id_token(id_token: str) -> dict[str, object]:
    """Valida um ID token e devolve as claims verificadas pelo Firebase."""
    firebase_app = _get_firebase_app()
    try:
        return auth.verify_id_token(id_token, app=firebase_app)
    except (
        auth.InvalidIdTokenError,
        auth.ExpiredIdTokenError,
        auth.RevokedIdTokenError,
    ) as error:
        raise HTTPException(
            status_code=401, detail="Token de cuidador inválido."
        ) from error
    except auth.CertificateFetchError as error:
        raise HTTPException(
            status_code=503,
            detail="Não foi possível validar o token com o Firebase.",
        ) from error
