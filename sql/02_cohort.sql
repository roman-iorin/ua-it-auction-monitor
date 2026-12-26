-- Одна процедура на рядок / One row per procedure
select a.auction_id, a.date_published, a.tender_deadline, a.auction_date, a.tender_attempts
from auctions a
where exists (
    select 1 from items i
    where i.auction_ref = a.id and i.classification_scheme = 'CAV'
      and i.classification_id in (
        '30000000-9', '30190000-7', '30200000-1', '30210000-4',
        '30230000-0', '30236000-2', '30237000-9', '30237100-0'
      )
)
order by a.date_published, a.auction_id;
