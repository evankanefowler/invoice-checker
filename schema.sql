CREATE TABLE tb_invoice_staging (
    id             INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    invoice_number TEXT,
    customer       TEXT,
    amount         TEXT,
    invoice_date   TEXT,
    raw_line       TEXT NOT NULL,
    loaded_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
