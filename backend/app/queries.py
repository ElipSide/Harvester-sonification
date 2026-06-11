"""SQL-запросы, отдающие данные в том же виде, что и демо-CSV выгрузки.

Источники в боевой БД serp_robot:
  * public.get_decl_for_ads  → декларации ФГИС (объём по дате/региону/культуре)
  * public.get_ann_for_ads   → объявления (кол-во)
  * public.get_news_for_ads  → новости (кол-во + топовый заголовок)
  * harvester_news.events    → события (граф связей)
  * harvester_news.topic_daily_stats → темы по дням
"""
from . import config

_EVENTS = f"{config.EVENTS_SCHEMA}.events"
_TOPICS = f"{config.EVENTS_SCHEMA}.topic_daily_stats"

# Декларации. Колонку «кол-во» отдаём под именем «объем», чтобы фронт распознал
# файл как декларации (он ищет колонку /объ[её]м/).
DECLARATIONS = """
    SELECT "дата", "регион", "продукт", "группа продуктов", "кол-во" AS "объем"
    FROM public.get_decl_for_ads
    ORDER BY "дата" DESC, "регион", "продукт"
"""

ANNOUNCEMENTS = """
    SELECT "дата", "регион", "продукт", "группа продуктов", "кол-во"
    FROM public.get_ann_for_ads
    ORDER BY "дата" DESC, "регион", "продукт"
"""

NEWS = """
    SELECT "дата", "регион", "продукт", "группа продуктов", "кол-во", "топ"
    FROM public.get_news_for_ads
    ORDER BY "дата" DESC, "регион", "продукт"
"""

EVENTS = f"""
    SELECT id, title, summary, sigma, news_count, sources_count, views,
           date_from, date_to, tags, topics, regions, products, created_at
    FROM {_EVENTS}
    ORDER BY date_from
"""

TOPICS_DAILY = f"""
    SELECT bucket_date, topic, topic_norm, news_count
    FROM {_TOPICS}
    ORDER BY bucket_date DESC, news_count DESC
"""
