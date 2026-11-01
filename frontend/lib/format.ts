const gbp = new Intl.NumberFormat("en-GB", { style: "currency", currency: "GBP" });
const day = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric" });

export const money = (v: string | number) => gbp.format(Number(v));
export const date = (iso: string) => day.format(new Date(iso.length === 10 ? `${iso}T00:00:00` : iso));

export interface Quarter {
  label: string;
  start: string;
  end: string;
}

/** EC reporting quarters (Jan–Mar, Apr–Jun, Jul–Sep, Oct–Dec), most recent first. */
export function recentQuarters(count = 6, today = new Date()): Quarter[] {
  const out: Quarter[] = [];
  let year = today.getFullYear();
  let q = Math.floor(today.getMonth() / 3);
  const pad = (n: number) => String(n).padStart(2, "0");
  const lastDay = [31, 30, 30, 31];
  for (let i = 0; i < count; i++) {
    out.push({
      label: `Q${q + 1} ${year} (${["Jan–Mar", "Apr–Jun", "Jul–Sep", "Oct–Dec"][q]})`,
      start: `${year}-${pad(q * 3 + 1)}-01`,
      end: `${year}-${pad(q * 3 + 3)}-${lastDay[q]}`,
    });
    q -= 1;
    if (q < 0) {
      q = 3;
      year -= 1;
    }
  }
  return out;
}
