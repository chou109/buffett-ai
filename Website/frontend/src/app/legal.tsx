import Link from "next/link";

export const SUPPORT_EMAIL = "felix@stamfordinvest.site";

export function LegalPage({
  title,
  eyebrow,
  children,
}: Readonly<{ title: string; eyebrow: string; children: React.ReactNode }>) {
  return (
    <main style={{ minHeight: "100vh", background: "#fcfaf5", color: "#123f35", padding: "48px 20px" }}>
      <article style={{ maxWidth: 760, margin: "0 auto", background: "#fff", borderRadius: 20, padding: "32px 28px", boxShadow: "0 12px 40px rgba(18,63,53,.08)" }}>
        <Link href="/" style={{ color: "#8d6428", textDecoration: "none", fontWeight: 700 }}>Buffett AI</Link>
        <p style={{ margin: "28px 0 8px", color: "#a36e24", letterSpacing: ".12em", fontSize: 13, fontWeight: 700 }}>{eyebrow}</p>
        <h1 style={{ margin: "0 0 28px", fontSize: 34, lineHeight: 1.2 }}>{title}</h1>
        <div style={{ color: "#263c37", lineHeight: 1.75, fontSize: 16 }}>{children}</div>
        <footer style={{ borderTop: "1px solid #e8e5dc", marginTop: 34, paddingTop: 18, display: "flex", gap: 18, flexWrap: "wrap", fontSize: 14 }}>
          <Link href="/privacy">隐私政策</Link>
          <Link href="/terms">服务条款</Link>
          <Link href="/support">支持与反馈</Link>
        </footer>
      </article>
    </main>
  );
}

export function Section({ title, children }: Readonly<{ title: string; children: React.ReactNode }>) {
  return (
    <section style={{ marginTop: 24 }}>
      <h2 style={{ fontSize: 21, margin: "0 0 8px" }}>{title}</h2>
      {children}
    </section>
  );
}
