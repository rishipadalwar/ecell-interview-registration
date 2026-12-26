# E-Cell interview registration

The interview registration site for the Entrepreneurship Cell at ABV-IIITM Gwalior. It opens on a short cinematic intro, a garage that grows into a city, then slides up the registration form.

**Live:** https://ecell-iiitm-interviews.vercel.app

## What it does

- Plays a 4-second intro, with a still image if the video is slow or autoplay is blocked, and no intro for people who prefer reduced motion
- Lets applicants rank teams by tapping them in order
- Tidies roll numbers (`2026img099` becomes `2026IMG-099`) and accepts one registration per roll number
- Keeps a draft on the device, so a refresh or a dropped connection doesn't lose answers
- Can be closed from the database at any time
- Lets visitors submit a registration but never read one

Plain HTML, CSS and JavaScript, with no build step. Supabase stores the registrations.

## Set it up

1. Create a [Supabase](https://supabase.com) project and run `supabase/schema.sql` in the SQL editor.
2. Copy `public/config.example.js` to `public/config.js`, then add your project URL and publishable key.
3. Serve the `public` folder. To try it locally: `python3 -m http.server -d public`.
4. Deploy `public` to any static host.

To close registration, set `registration_open` to `false` in the `settings` table.

### Show registrations in a Google Sheet (optional)

1. Deploy the export function: `supabase functions deploy export --no-verify-jwt`.
2. Get your export key: `select key from private.export_key;`
3. Put this in cell A1 of a Sheet and allow access when asked:

   ```
   =IMPORTDATA("https://YOUR-PROJECT.supabase.co/functions/v1/export?key=YOUR-KEY")
   ```

Anyone who can open that Sheet can see the key and every applicant's phone number, so share it carefully.

## Change the questions

The questions are in `public/index.html`. Each one also has a key in `public/app.js`, `supabase/schema.sql` and the export function, so update all four together.

## The intro

`intro/render.py` builds and renders the scene with Blender, and `intro/encode.py` turns the frames into the two videos in `public/img`. You only need these to change the intro.

## License

[MIT](LICENSE). The E-Cell name and logo belong to E-Cell, ABV-IIITM Gwalior, and aren't covered by it. Replace them if you reuse this.
