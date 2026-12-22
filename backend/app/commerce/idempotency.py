"""Keyed retries: the same request returns the stored result, a changed one conflicts.

Call only while holding the commerce gate.
"""

import json
import uuid

from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from app.core.contracts import ErrorCode
from app.core.crypto import Secrets, digest
from app.core.errors import DomainError


class Retry[Result: BaseModel]:
    def __init__(
        self,
        secrets: Secrets,
        actor: uuid.UUID,
        operation: str,
        key: str | None,
        request: dict[str, object],
        model: type[Result],
    ) -> None:
        self.secrets = secrets
        self.model = model
        self.key = key
        self.values: dict[str, object] = {}
        if key is not None:
            canonical = json.dumps(request, sort_keys=True, default=str)
            self.values = {
                "actor": actor,
                "operation": operation,
                "key": digest(secrets.token, key),
                "request": digest(secrets.token, canonical),
            }

    async def stored(self, tx: AsyncConnection) -> Result | None:
        if self.key is None:
            return None
        row = (
            await tx.execute(
                text(
                    "SELECT request_digest, result, expires_at <= clock_timestamp() AS expired "
                    "FROM twiggy.idempotency_results WHERE actor_id = :actor "
                    "AND operation = :operation AND key_digest = :key"
                ),
                self.values,
            )
        ).first()
        if row is None:
            return None
        if row.expired or row.result is None:
            raise DomainError(ErrorCode.IDEMPOTENCY_EXPIRED)
        if row.request_digest != self.values["request"]:
            raise DomainError(ErrorCode.IDEMPOTENCY_CONFLICT)
        return self.model.model_validate_json(self.secrets.unseal(row.result))

    async def save(self, tx: AsyncConnection, result: Result, expires: bool = True) -> Result:
        if self.key is not None:
            await tx.execute(
                text(
                    "INSERT INTO twiggy.idempotency_results (actor_id, operation, key_digest, "
                    "request_digest, result, expires_at) VALUES (:actor, :operation, :key, "
                    ":request, :result, CASE WHEN :expires THEN now() + interval '24 hours' END)"
                ),
                self.values
                | {
                    "result": self.secrets.seal(result.model_dump_json().encode()),
                    "expires": expires,
                },
            )
        return result
