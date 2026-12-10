CREATE TABLE IF NOT EXISTS salles (
    nom      TEXT PRIMARY KEY,
    capacite INT NOT NULL
);

INSERT INTO salles (nom, capacite) VALUES
    ('Amphi A', 200),
    ('Salle 12', 40),
    ('Labo Info 3', 30)
ON CONFLICT DO NOTHING;
