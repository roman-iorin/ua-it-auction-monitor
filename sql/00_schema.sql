pragma foreign_keys = on;

create table if not exists auctions (
    id text primary key not null,
    auction_id text not null unique,
    lot_id text,
    previous_auction_id text,

    title text,
    description text,

    organizer text,
    organizer_id text,
    organizer_id_scheme text,

    date_published text,
    date_modified text not null,
    auction_date text,
    tender_deadline text,
    date_completed text,

    starting_price integer,
    currency text,
    vat_included integer check (vat_included in (0, 1)),
    guarantee integer,
    registration_fee integer,
    minimal_step integer,

    status text,
    sale_type text,
    selling_method text,
    tender_attempts integer,

    created_at text default current_timestamp,
    updated_at text default current_timestamp
);

create table if not exists items (
    auction_ref text not null,
    item_id text not null,

    description text,

    classification_scheme text,
    classification_id text,
    classification_description text,

    quantity real,
    unit_code text,
    unit_name text,

    country text,
    region text,
    locality text,

    created_at text default current_timestamp,
    updated_at text default current_timestamp,

    primary key (auction_ref, item_id),

    foreign key (auction_ref)
        references auctions(id)
        on delete restrict
);

create index if not exists idx_auctions_date_modified
    on auctions(date_modified);

create index if not exists idx_auctions_date_published
    on auctions(date_published);

create index if not exists idx_auctions_previous_id
    on auctions(previous_auction_id);

create index if not exists idx_auctions_organizer_id
    on auctions(organizer_id);

create index if not exists idx_auctions_status
    on auctions(status);

create index if not exists idx_items_classification
    on items(classification_scheme, classification_id);

