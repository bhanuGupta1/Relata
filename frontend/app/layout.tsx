import "./globals.css";
import Nav from "./nav";

export const metadata = {
  title: "Relata — Relationship Intelligence OS",
  description: "Turn conversations into trusted introductions and measurable outcomes.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="shell">
          <aside className="sidebar">
            <div className="logo">Rela<span>ta</span></div>
            <div className="tagline">Relationship Intelligence OS</div>
            <Nav />
          </aside>
          <main className="main">{children}</main>
        </div>
      </body>
    </html>
  );
}
