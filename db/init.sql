CREATE TABLE IF NOT EXISTS notes (
    id         SERIAL PRIMARY KEY,
    text       VARCHAR(200) NOT NULL,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT now()
);
INSERT INTO notes (text) VALUES ('Hola desde la base de datos');
