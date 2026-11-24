"""Translate Spanish field names and values at the input boundary."""
import json

TABLES = {
    "dias": "days", "periodos": "periods", "maestros": "instructors", "grupos": "groups",
    "salones": "rooms", "cursos": "courses", "materias": "subjects",
    "compatibilidad": "eligibility", "disponibilidad": "availability",
    "recepcion": "reception", "configuracion": "settings", "bloqueos": "blocks",
    "fijas": "fixed", "preferencias": "preferences",
}
COMMON = {
    "dia": "day", "orden": "order", "periodo": "period", "inicio": "start", "fin": "end",
    "nombre": "name", "maestro": "instructor", "max_diario": "max_daily", "alumnos": "size",
    "capacidad": "capacity", "tipo": "type", "grupo": "group", "sesiones": "sessions",
    "duracion": "duration", "tipo_salon": "room_type", "dias_distintos": "distinct_days",
    "materia": "subject", "max_horas_dia": "max_daily", "consecutivas": "consecutive",
    "min_horas_continuas": "min_block", "activo": "active", "min_semanal": "min_weekly",
    "max_semanal": "max_weekly", "disponibilidad_sin_respuesta": "allow_no_response",
    "penalizacion_huecos": "gap_penalty", "entidad": "entity", "salon": "room",
    "curso": "course", "sesion": "session", "penalizacion": "penalty", "prioridad": "rank",
    "experiencia": "experience", "estado": "status", "respuesta": "answer",
    "decision": "decision", "respuesta_id": "response_id", "fecha": "date", "detalle": "detail",
    "autorizar_error": "allow_duplicate_subjects", "errores": "errors", "semestre": "semester",
    "clave": "key", "valor": "value",
}
VALUES = {
    "entity": {
        "maestro": "instructor", "grupo": "group", "curso": "course", "salon": "room",
    },
    "status": {"APROBADO": "APPROVED", "RECHAZADO": "REJECTED", "PENDIENTE": "PENDING",
               "SIN_RESPUESTA": "NO_RESPONSE"},
    "experience": {"SI": "YES", "NO_DECLARADA": "UNDECLARED"},
    "decision": {"DISPONIBLE": "AVAILABLE", "PREFERENCIA": "PREFERENCE", "BLOQUEO": "BLOCK",
                 "PENDIENTE": "PENDING"},
    "answer": {"Disponible": "Available", "Prefiero evitarlo": "Prefer to avoid",
               "No disponible": "Unavailable"},
    "key": {"peso_materias": "subject_weight", "peso_horario": "time_weight",
            "penalizacion_evitar": "avoidance_penalty"},
}


def translate(field, value):
    """Preserve IDs and day labels exactly while translating controlled values."""
    if field == "errors" and value:
        try:
            errors = json.loads(value)
        except (TypeError, ValueError):
            return value
        if isinstance(errors, list):
            return json.dumps([
                e.replace("Materia repetida: ", "Duplicate subject: ", 1)
                if isinstance(e, str) and e.startswith("Materia repetida: ") else e for e in errors
            ], ensure_ascii=False)
    return VALUES.get(field, {}).get(value, value)
