-- Зріз за кодами / Counts by code
select
    i.classification_id,
    i.classification_description,
    count(*) as total_items,
    count(distinct a.id) as total_auctions,
    count(distinct a.organizer_id) as total_organizers
from items i
inner join auctions a
    on a.id = i.auction_ref
where i.classification_scheme = 'CAV'
    and (
        i.classification_id like '301%'
        or i.classification_id like '302%'
        or i.classification_id like '31154%'
        or i.classification_id like '317%'
        or i.classification_id like '324%'
        or i.classification_id like '325%'
    )
group by
    i.classification_id,
    i.classification_description
order by i.classification_id;

-- Унікальні процедури / Unique procedures
with target_ids as (
    select distinct
        auction_ref
    from items
    where classification_scheme = 'CAV'
        and (
            substr(classification_id, 1, 3)
                in ('301', '302', '317', '324', '325')
            or classification_id like '31154%'
        )
)
select
    count(*) as total_auctions,
    count(distinct a.organizer_id) as unique_organizers,
    count(a.previous_auction_id) as repeated_auctions,
    sum(case
        when a.status = 'complete'
        then 1 else 0
    end) as completed,
    sum(case
        when a.status = 'unsuccessful'
        then 1 else 0
    end) as unsuccessful,
    sum(case
        when a.status = 'active_tendering'
        then 1 else 0
    end) as active_tendering,
    round(
        100.0 * count(*) /
        (select count(*) from auctions), 2
    ) as share_percent
from target_ids t
inner join auctions a
    on a.id = t.auction_ref;

-- Вибірка одного продавця / Single seller example
select
    a.auction_id,
    a.lot_id,
    date(a.date_published) as publication_date,
    a.title,
    i.quantity,
    i.unit_name,
    round(a.starting_price / 100.0, 2)
        as starting_price,
    case
        when i.quantity > 0
            and i.unit_code = 'H87'
            and ic.item_count = 1
        then round(
            a.starting_price / 100.0 / i.quantity, 2
        )
    end as estimated_unit_price,
    a.currency,
    a.vat_included,
    a.tender_attempts,
    a.status,
    a.previous_auction_id
from items i
inner join auctions a
    on a.id = i.auction_ref
inner join (
    select
        auction_ref,
        count(*) as item_count
    from items
    group by auction_ref
) ic
    on ic.auction_ref = a.id
where i.classification_id = '30000000-9'
    and i.classification_scheme = 'CAV'
    and a.organizer = 'ТОВ "Нова пошта"'
order by
    a.lot_id,
    a.date_published;
