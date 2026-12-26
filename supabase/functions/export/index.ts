import { createClient } from 'jsr:@supabase/supabase-js@2';

// Read-only CSV of registrations for the team's Google Sheet. Needs the secret key in ?key=.
const COLUMNS: [string, string][] = [
  ['submitted_at', 'Submitted at (IST)'],
  ['name', 'Name'],
  ['roll_number', 'Roll number'],
  ['phone_number', 'Phone number'],
  ['first_choice', 'First choice'],
  ['second_choice', 'Second choice'],
  ['third_choice', 'Third choice'],
  ['why_first_team', 'Why did you put your first-choice team first?'],
  ['why_ecell', 'Why E-Cell?'],
  ['standout_quality', 'One quality that makes you stand out'],
  ['batchmates_say', 'What your batchmates say or count on you for'],
  ['event_to_fix', "One event you'd fix, and how"],
  ['hours_and_commitments', 'Hours a week, and other commitments'],
];

const cell = (v: unknown) => {
  let s = String(v ?? '').replace(/\s*\r?\n\s*/g, ' / ');
  if (/^[=+\-@\t]/.test(s)) s = "'" + s; // never let an answer run as a formula
  return '"' + s.replace(/"/g, '""') + '"';
};
const ist = (v: string) => new Date(v).toLocaleString('sv-SE', { timeZone: 'Asia/Kolkata' });

Deno.serve(async (req: Request) => {
  const key = new URL(req.url).searchParams.get('key') ?? '';
  if (!/^[0-9a-f]{64}$/.test(key)) return new Response('Not found', { status: 404 });
  const db = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!);
  const { data, error } = await db.rpc('export_registrations', { k: key });
  if (error) {
    console.error(error);
    return new Response('Export failed', { status: 500 });
  }
  const rows = (data ?? []).map((r: Record<string, string>) =>
    COLUMNS.map(([c]) => cell(c === 'submitted_at' ? ist(r[c]) : r[c])).join(','));
  const csv = [COLUMNS.map(([, h]) => cell(h)).join(','), ...rows].join('\n');
  return new Response(csv, { headers: { 'Content-Type': 'text/csv; charset=utf-8', 'Cache-Control': 'no-store' } });
});
