CREATE SCHEMA IF NOT EXISTS publish;

CREATE TABLE IF NOT EXISTS publish.impacto_muscular(
    id_serie   VARCHAR,
    fecha       DATE    NOT NULL,
    grupo       VARCHAR,
    series      FLOAT   NOT NULL,
    si        FLOAT   NOT NULL,
    rpe       FLOAT   NOT NULL,
    rir       FLOAT   NOT NULL,
    por_rm    FLOAT,              -- NULL for a series without weight
    CHECK((series > 0)),
    CHECK((si >= 0)),
    CHECK(((0 <= rpe) AND (rpe <= 10))),
    CHECK((rir >= 0)),
    CHECK(((0 <= por_rm) AND (por_rm <= 1))),
    PRIMARY KEY(id_serie, grupo)
);
