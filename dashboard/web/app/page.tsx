import { getLang } from "@/lib/i18n-server";

// Placeholder until Task 14 builds the Readiness page.
export default async function Home() {
  const lang = await getLang();
  return (
    <h1 className="page-h1">
      {lang === "en" ? "Is this IDS ready for another cell site?" : "Siapkah IDS ini dipasang di base station lain?"}
    </h1>
  );
}
