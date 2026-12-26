-- 1. Пошук комп'ютерної техніки за класифікатором CAV
-- CAV 302 inventory, one row per item

select
    a.auction_id,
    date(a.date_published) as publication_date,
    a.title,
    a.organizer,
    i.classification_id,
    i.classification_description,
    i.quantity,
    i.unit_name,
    i.region,
    round(a.starting_price / 100.0, 2) as starting_price,
    a.currency,
    a.status,
    a.tender_attempts,
    a.previous_auction_id
from auctions a
inner join items i
    on a.id = i.auction_ref
where i.classification_scheme = 'CAV'
    and i.classification_id like '302%'
order by a.date_published desc;

-- 2. Пошук ІТ-обладнання за ключовими словами
-- Text hits outside CAV 302, including false positives
-- серед аукціонів, які не потрапили до категорії CAV 302

with search_data as (
    select
        a.id,
        a.auction_id,
        a.title,
        a.organizer,
        a.selling_method,
        a.starting_price,
        a.status,
        coalesce(a.title, '') || ' ' ||
        coalesce(a.description, '') || ' ' ||
        coalesce(group_concat(i.description, ' '), '')
            as search_text
    from auctions a
    left join items i
        on a.id = i.auction_ref
    group by a.id
)
select
    s.auction_id,
    s.title,
    s.organizer,
    s.selling_method,
    round(s.starting_price / 100.0, 2) as starting_price,
    s.status
from search_data s
where (
       search_text glob '*[Кк]омп*ютер*'
    or search_text glob '*[Нн]оутбук*'
    or search_text glob '*[Мм]онітор*'
    or search_text glob '*[Сс]истемн*блок*'
    or search_text glob '*[Пп]ринтер*'
    or search_text glob '*[Сс]ервер*'
    or search_text glob '*[Оо]ргтехнік*'
    or search_text glob '*[Оо]фісн*технік*'
    or search_text glob '*[Пп]ланшет*'
    or search_text glob '*[Сс]канер*'
    or search_text glob '*[Пп]роцесор*'
    or search_text like '%ThinkPad%'
    or search_text like '%ThinkCentre%'
    or search_text like '%OptiPlex%'
    or search_text like '%EliteBook%'
    or search_text like '%ProBook%'
    or search_text like '%Latitude%'
    or search_text like '%Lenovo%'
    or search_text like '%Dell%'
)
and not exists (
    select 1
    from items i
    where i.auction_ref = s.id
        and i.classification_scheme = 'CAV'
        and i.classification_id like '302%'
)
order by s.selling_method, s.starting_price desc;

-- 3. Дослідження класифікації серверного обладнання
-- Check how six server auctions were classified

select
    a.auction_id,
    a.title,
    i.classification_scheme,
    i.classification_id,
    i.classification_description,
    i.quantity,
    round(a.starting_price / 100.0, 2) as starting_price,
    a.tender_attempts,
    a.status
from auctions a
inner join items i
    on a.id = i.auction_ref
where a.auction_id in (
    'ALE001-UA-20261120-65521',
    'ALE001-UA-20261120-78200',
    'ALE001-UA-20261120-35191',
    'ALE001-UA-20261120-57381',
    'ALE001-UA-20261120-67739',
    'ALE001-UA-20261120-35982'
)
order by i.classification_id, a.starting_price desc;

-- 4. Аналіз групи телекомунікаційного обладнання CAV 325
-- Count telecom items and distinct auctions

select
    i.classification_id,
    i.classification_description,
    count(*) as total_items,
    count(distinct a.id) as total_auctions,
    count(distinct a.organizer_id) as total_organizers
from items i
inner join auctions a
    on i.auction_ref = a.id
where i.classification_scheme = 'CAV'
    and i.classification_id like '325%'
group by
    i.classification_id,
    i.classification_description
order by total_auctions desc;

-- 5. Детальний перегляд майна групи CAV 325
-- Inspect CAV 325 descriptions

select
    a.auction_id,
    substr(a.title, 1, 150) as title,
    a.organizer,
    i.classification_id,
    i.quantity,
    i.unit_name,
    round(a.starting_price / 100.0, 2) as starting_price,
    a.currency,
    a.status,
    a.tender_attempts
from auctions a
inner join items i
    on a.id = i.auction_ref
where i.classification_scheme = 'CAV'
    and i.classification_id like '325%'
order by
    i.classification_id,
    a.starting_price desc;

-- 6. Дослідження класифікаторів майна групи CAV 3
-- Profile the broader CAV 3 prefix

select
    i.classification_id,
    i.classification_description,
    count(*) as total_items,
    count(distinct i.auction_ref) as total_auctions
from items i
where i.classification_scheme = 'CAV'
    and i.classification_id like '3%'
group by
    i.classification_id,
    i.classification_description
order by i.classification_id;

-- 7. Дослідження суміжних категорій ІТ-обладнання
-- Review neighbouring categories and negative controls

select
    a.auction_id,
    substr(a.title, 1, 120) as title,
    substr(i.description, 1, 120) as item_description,
    a.organizer,
    i.classification_id,
    i.quantity,
    i.unit_name,
    round(a.starting_price / 100.0, 2) as starting_price,
    a.currency,
    a.status,
    a.tender_attempts
from auctions a
inner join items i
    on a.id = i.auction_ref
where i.classification_scheme = 'CAV'
    and i.classification_id in (
        '30123200-9',
        '31154000-0',
        '31710000-6',
        '31712000-0',
        '32250000-0',
        '32420000-3',
        '38300000-8'
    )
order by
    i.classification_id,
    a.starting_price desc;

-- 8. Детальний аналіз потенційно цікавих лотів
-- Compare four hand-picked cases

select
    a.auction_id,
    a.title,
    a.description,
    i.description as item_description,
    i.quantity,
    i.unit_name,
    round(a.starting_price / 100.0, 2) as starting_price,
    a.vat_included,
    a.tender_attempts,
    a.previous_auction_id
from auctions a
inner join items i
    on a.id = i.auction_ref
where a.auction_id in (
    'CSE001-UA-20261202-84813',
    'CSE001-UA-20261202-72772',
    'BSE001-UA-20261118-25960',
    'BSE001-UA-20261210-32043'
)
order by a.starting_price;

-- 9. Аналіз зв'язків між повторними аукціонами
-- Measure coverage of explicit references
select
    count(*) as total_auctions,
    count(a.previous_auction_id) as repeated_auctions,
    count(p.auction_id) as previous_auction_found,
    count(a.previous_auction_id) - count(p.auction_id) as previous_auction_missing,
    round(100.0 * count(p.auction_id) /
        nullif(count(a.previous_auction_id), 0), 2) as coverage_percent
from auctions a
left join auctions p
    on a.previous_auction_id = p.auction_id;

-- 10. Розподіл аукціонів за номером спроби
-- Count procedures by attempt and selected statuses
select
    tender_attempts,
    count(*) as total_auctions,
    sum(case
        when status = 'complete'
        then 1 else 0
    end) as completed,
    sum(case
        when status = 'unsuccessful'
        then 1 else 0
    end) as unsuccessful,
    sum(case
        when status = 'active_tendering'
        then 1 else 0
    end) as active_tendering
from auctions
group by tender_attempts
order by tender_attempts;

-- 11. Аналіз зміни стартових цін повторних аукціонів
-- Compare starting prices against linked procedures
select
    count(*) as total_pairs,
    sum(case
        when a.starting_price < p.starting_price
        then 1 else 0
    end) as price_decreased,
    sum(case
        when a.starting_price = p.starting_price
        then 1 else 0
    end) as price_unchanged,
    sum(case
        when a.starting_price > p.starting_price
        then 1 else 0
    end) as price_increased
from auctions a
inner join auctions p
    on a.previous_auction_id = p.auction_id
where a.currency = p.currency
    and a.vat_included = p.vat_included
    and a.starting_price is not null
    and p.starting_price is not null;

-- 12. Розподіл відсотків зниження стартової ціни
-- Distribution of reductions among comparable pairs
with price_changes as (
    select
        a.auction_id,
        a.selling_method,
        round(
            100.0 * (p.starting_price - a.starting_price)
            / p.starting_price, 1
        ) as discount_percent
    from auctions a
    inner join auctions p
        on a.previous_auction_id = p.auction_id
    where a.currency = p.currency
    and a.vat_included = p.vat_included
    and a.starting_price is not null
    and p.starting_price is not null
        and p.starting_price > 0
        and a.starting_price < p.starting_price
)
select
    discount_percent,
    count(*) as total_auctions,
    round(
        100.0 * count(*) / sum(count(*)) over (), 2
    ) as percentage
from price_changes
group by discount_percent
order by total_auctions desc;

-- 13. Аукціони з найбільшою кількістю спроб продажу
-- Find unusually high attempt numbers
select
    auction_id,
    substr(title, 1, 120) as title,
    organizer,
    selling_method,
    tender_attempts,
    round(starting_price / 100.0, 2) as starting_price,
    currency,
    status
from auctions
where tender_attempts >= 30
order by tender_attempts desc;

-- 14. Аналіз повторних торгів у цільових категоріях ІТ-обладнання
-- Inspect links for selected IT categories
with target_auctions as (
    select a.*
    from auctions a
    where exists (
        select 1
        from items i
        where i.auction_ref = a.id
            and i.classification_scheme = 'CAV'
            and (
                i.classification_id like '302%'
                or i.classification_id like '317%'
                or i.classification_id like '324%'
                or i.classification_id like '325%'
                or i.classification_id = '31154000-0'
            )
    )
    and a.selling_method not like '%PropertyLease%'
)
select
    a.auction_id,
    substr(a.title, 1, 100) as title,
    a.tender_attempts,
    a.status,
    round(a.starting_price / 100.0, 2) as current_price,
    round(p.starting_price / 100.0, 2) as previous_price,
    case
        when p.starting_price > 0
            and a.currency = p.currency
            and a.vat_included = p.vat_included
        then round(
            100.0 * (p.starting_price - a.starting_price)
            / p.starting_price, 2
        )
    end as discount_percent,
    a.previous_auction_id
from target_auctions a
left join auctions p
    on a.previous_auction_id = p.auction_id
order by a.tender_attempts desc;
