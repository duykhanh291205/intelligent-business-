CREATE TABLE IF NOT EXISTS public.stores (
    "Store" integer PRIMARY KEY CHECK ("Store" > 0),
    "StoreType" text,
    "Assortment" text,
    "CompetitionDistance" integer,
    "CompetitionOpenSinceMonth" integer,
    "CompetitionOpenSinceYear" integer,
    "Promo2" integer CHECK ("Promo2" IN (0, 1)),
    "Promo2SinceWeek" integer,
    "Promo2SinceYear" integer,
    "PromoInterval" text
);

CREATE TABLE IF NOT EXISTS public.sales_history (
    "Store" integer NOT NULL REFERENCES public.stores ("Store"),
    "DayOfWeek" integer NOT NULL CHECK ("DayOfWeek" BETWEEN 1 AND 7),
    "Date" date NOT NULL,
    "Sales" integer NOT NULL CHECK ("Sales" >= 0),
    "Customers" integer NOT NULL CHECK ("Customers" >= 0),
    "Open" integer NOT NULL CHECK ("Open" IN (0, 1)),
    "Promo" integer NOT NULL CHECK ("Promo" IN (0, 1)),
    "StateHoliday" text NOT NULL CHECK ("StateHoliday" IN ('0', 'a', 'b', 'c')),
    "SchoolHoliday" integer NOT NULL CHECK ("SchoolHoliday" IN (0, 1)),
    PRIMARY KEY ("Store", "Date")
);
CREATE INDEX IF NOT EXISTS sales_history_date_idx ON public.sales_history ("Date", "Store");

CREATE TABLE IF NOT EXISTS public.future_calendar (
    "Id" integer NOT NULL UNIQUE,
    "Store" integer NOT NULL REFERENCES public.stores ("Store"),
    "DayOfWeek" integer NOT NULL CHECK ("DayOfWeek" BETWEEN 1 AND 7),
    "Date" date NOT NULL,
    "Open" integer CHECK ("Open" IN (0, 1)),
    "Promo" integer NOT NULL CHECK ("Promo" IN (0, 1)),
    "StateHoliday" text NOT NULL CHECK ("StateHoliday" IN ('0', 'a', 'b', 'c')),
    "SchoolHoliday" integer NOT NULL CHECK ("SchoolHoliday" IN (0, 1)),
    PRIMARY KEY ("Store", "Date")
);
