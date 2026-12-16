CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS rag_chunks (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 tenant text NOT NULL, digest text NOT NULL, title text NOT NULL,
 page integer NOT NULL, offset_chars integer NOT NULL, content text NOT NULL,
 embedding vector(384) NOT NULL,
 search_vector tsvector GENERATED ALWAYS AS (to_tsvector('english',content)) STORED,
 UNIQUE(tenant,digest,page,offset_chars)
);
CREATE INDEX IF NOT EXISTS rag_tenant_idx ON rag_chunks(tenant);
CREATE INDEX IF NOT EXISTS rag_fts_idx ON rag_chunks USING gin(search_vector);
