-- Run once in the Supabase SQL editor.
-- Visitors can submit a registration through register(). They can never read the table.

create table public.registrations (
  id bigint generated always as identity primary key,
  submitted_at timestamptz not null default now(),
  name text not null check (char_length(name) between 1 and 100),
  roll_number text not null unique check (roll_number ~ '^20[0-9]{2}[A-Z]{2,4}-[0-9]{3}$'),
  phone_number text not null check (phone_number ~ '^[6-9][0-9]{9}$'),
  first_choice text not null,
  second_choice text not null,
  third_choice text not null,
  why_first_team text not null,
  why_ecell text not null,
  standout_quality text not null,
  batchmates_say text not null,
  event_to_fix text not null,
  hours_and_commitments text not null
);

-- One row. Set registration_open to false to close the form.
create table public.settings (
  id boolean primary key default true check (id),
  registration_open boolean not null default true
);
insert into public.settings default values;

alter table public.registrations enable row level security;
alter table public.settings enable row level security;
revoke all on public.registrations, public.settings from anon, authenticated;

-- Secret key for the CSV export, generated fresh for each project.
create schema private;
revoke all on schema private from public, anon, authenticated;
create table private.export_key (key text not null);
insert into private.export_key
  select replace(gen_random_uuid()::text || gen_random_uuid()::text, '-', '');

create function public.registration_open() returns boolean
language sql stable security definer set search_path = '' as
$$ select registration_open from public.settings $$;

create function public.register(payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  teams constant text[] := array['Operations and event management', 'Technical team', 'Design team'];
  t text[];
  a text[];
  v_name text := left(btrim(coalesce(payload->>'name', '')), 100);
  v_roll text := coalesce(payload->>'roll', '');
  v_phone text := coalesce(payload->>'phone', '');
begin
  if not (select registration_open from public.settings) then
    return jsonb_build_object('ok', false, 'code', 'closed');
  end if;
  if jsonb_typeof(payload->'teams') is distinct from 'array' then
    return jsonb_build_object('ok', false, 'code', 'invalid');
  end if;
  select array_agg(x) into t from jsonb_array_elements_text(payload->'teams') x;
  select array_agg(left(btrim(coalesce(payload->>k, '')), 2000) order by n) into a
    from unnest(array['whyteam', 'whyecell', 'quality', 'batchmates', 'fix', 'hours']) with ordinality q(k, n);
  if v_name = '' or v_roll !~ '^20[0-9]{2}[A-Z]{2,4}-[0-9]{3}$' or v_phone !~ '^[6-9][0-9]{9}$'
     or coalesce(cardinality(t), 0) <> 3 or not (t @> teams) or '' = any(a) then
    return jsonb_build_object('ok', false, 'code', 'invalid');
  end if;
  insert into public.registrations (name, roll_number, phone_number, first_choice, second_choice, third_choice,
    why_first_team, why_ecell, standout_quality, batchmates_say, event_to_fix, hours_and_commitments)
  values (v_name, v_roll, v_phone, t[1], t[2], t[3], a[1], a[2], a[3], a[4], a[5], a[6])
  on conflict (roll_number) do nothing;
  if not found then
    return jsonb_build_object('ok', false, 'code', 'duplicate');
  end if;
  return jsonb_build_object('ok', true);
end $$;

create function public.export_registrations(k text) returns setof public.registrations
language sql stable security definer set search_path = '' as
$$ select r.* from public.registrations r
   where exists (select 1 from private.export_key e where e.key = k) order by r.id $$;

revoke all on function public.registration_open(), public.register(jsonb), public.export_registrations(text)
  from public, anon, authenticated;
grant execute on function public.registration_open(), public.register(jsonb) to anon;
grant execute on function public.export_registrations(text) to service_role;
