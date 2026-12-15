create table if not exists public.products (
    id uuid primary key default gen_random_uuid(),
    name text not null unique check (length(trim(name)) > 0),
    description text not null default '',
    colors text[] not null default array[]::text[],
    capacities_ml integer[] not null default array[]::integer[],
    acetate_available boolean not null default false,
    active boolean not null default true,
    created_at timestamptz not null default now()
);

create table if not exists public.orders (
    id uuid primary key default gen_random_uuid(),
    created_at timestamptz not null default now(),
    customer_name text not null check (length(trim(customer_name)) > 0),
    customer_phone text not null default '',
    product_id uuid not null references public.products(id),
    product_name text not null,
    capacity_ml integer check (capacity_ml is null or capacity_ml > 0),
    color text not null default '',
    art_width_cm numeric(6, 2),
    art_height_cm numeric(6, 2),
    orientation text not null default 'A definir'
        check (orientation in ('A definir', 'Horizontal', 'Vertical', 'Transversal')),
    quantity integer not null check (quantity between 1 and 500),
    acetate_box boolean not null default false,
    notes text not null default '',
    status text not null default 'Novo'
        check (status in ('Novo', 'Confirmado', 'Em produção', 'Pronto', 'Entregue', 'Cancelado'))
);

alter table public.products enable row level security;
alter table public.orders enable row level security;

drop policy if exists "Public can view active products" on public.products;
create policy "Public can view active products"
    on public.products
    for select
    to anon, authenticated
    using (active = true);

drop policy if exists "Public can submit orders" on public.orders;
create policy "Public can submit orders"
    on public.orders
    for insert
    to anon, authenticated
    with check (
        status = 'Novo'
        and exists (
            select 1
            from public.products
            where products.id = product_id
              and products.active = true
        )
    );

grant select on public.products to anon, authenticated;
grant insert (
    id,
    customer_name,
    customer_phone,
    product_id,
    product_name,
    capacity_ml,
    color,
    art_width_cm,
    art_height_cm,
    orientation,
    quantity,
    acetate_box,
    notes,
    status
) on public.orders to anon, authenticated;
grant all on public.products, public.orders to service_role;

insert into public.products (
    name,
    description,
    colors,
    capacities_ml,
    acetate_available,
    active
)
values
    (
        'Copo Stanley (470 ml)',
        'Copo Stanley com capacidade de 470 ml.',
        array[]::text[],
        array[470]::integer[],
        true,
        true
    ),
    (
        'Copo 4x1',
        'Personalize com a cor e os detalhes desejados.',
        array[]::text[],
        array[]::integer[],
        true,
        true
    )
on conflict (name) do nothing;
