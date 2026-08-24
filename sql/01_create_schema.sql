CREATE SCHEMA IF NOT EXISTS lab;
 
CREATE TABLE IF NOT EXISTS lab.support_tickets (
    ticket_id       INTEGER PRIMARY KEY,
    customer_id     VARCHAR(10) NOT NULL,
    category        VARCHAR(40) NOT NULL,
    priority        VARCHAR(10) NOT NULL,
    assigned_agent  VARCHAR(80),              -
    opened_at       TIMESTAMP NOT NULL,
    resolved_at     TIMESTAMP,                
    status          VARCHAR(20) NOT NULL,
 
    CONSTRAINT ck_priority_known CHECK (
        priority IN ('Low', 'Medium', 'High')
    ),
    CONSTRAINT ck_status_known CHECK (
        status IN ('Open', 'In Progress', 'Resolved', 'Closed')
    ),
    CONSTRAINT ck_resolved_not_before_opened CHECK (
        resolved_at IS NULL OR resolved_at >= opened_at
    ),
    CONSTRAINT ck_customer_id_format CHECK (
        customer_id ~ '^C[0-9]{4}$'
    )
);
