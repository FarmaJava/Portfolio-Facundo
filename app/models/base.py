"""Model mixin with shared persistence behavior and an abstract display contract."""
from datetime import datetime, timezone
from ..extensions import db

class TimestampedEntity(db.Model):
    # ABSTRACCIÓN: centraliza columnas comunes y define el contrato display_label.
    __abstract__ = True
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    def display_label(self):
        raise NotImplementedError('Cada entidad concreta implementa display_label().')
