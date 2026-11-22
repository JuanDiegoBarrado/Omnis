CREATE SCHEMA IF NOT EXISTS publish;

CREATE TABLE IF NOT EXISTS publish.carga_semanal_zona(
    inicio_semana   DATE,               -- Monday of its ISO week
    anio_iso        INTEGER NOT NULL,
    semana_iso      INTEGER NOT NULL,
    zona            VARCHAR,
    series          FLOAT   NOT NULL,
    si              FLOAT   NOT NULL,
    rpe_medio       FLOAT,              -- NULL in a week without series of the zona
    por_rm_medio    FLOAT,              -- NULL in a week without series of the zona with weight
    CHECK(((1 <= semana_iso) AND (semana_iso <= 53))),
    CHECK((series >= 0)),
    CHECK((si >= 0)),
    CHECK(((0 <= rpe_medio) AND (rpe_medio <= 10))),
    CHECK(((0 <= por_rm_medio) AND (por_rm_medio <= 1))),
    PRIMARY KEY(inicio_semana, zona)
);
