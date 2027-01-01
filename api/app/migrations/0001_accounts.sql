-- Accounts and sign-in. Times are Unix seconds (UTC). Tokens are stored only as hashes.

-- Only people who have confirmed their email address are in this table.
CREATE TABLE users (
    id TEXT PRIMARY KEY,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('graduate', 'employer', 'admin')),
    created_at INTEGER NOT NULL
);

-- Each registration waits here with its own password until its own link is opened, so
-- confirming an address never activates a password that someone else chose for it.
CREATE TABLE pending_registrations (
    id TEXT PRIMARY KEY,
    email TEXT NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('graduate', 'employer')),
    token_hash TEXT NOT NULL UNIQUE,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL
);
CREATE INDEX pending_registrations_email ON pending_registrations (email, created_at);

CREATE TABLE sessions (
    token_hash TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    created_at INTEGER NOT NULL,
    expires_at INTEGER NOT NULL
);
CREATE INDEX sessions_user ON sessions (user_id);

CREATE TABLE password_resets (
    token_hash TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    expires_at INTEGER NOT NULL
);
CREATE INDEX password_resets_user ON password_resets (user_id);

-- Counts recent sign-in attempts and emails, to slow down guessing and flooding.
CREATE TABLE attempts (
    kind TEXT NOT NULL,
    email TEXT NOT NULL,
    created_at INTEGER NOT NULL
);
CREATE INDEX attempts_lookup ON attempts (kind, email, created_at);
