"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS: [string, string, string, string][] = [
  ["/capture", "1", "Signal Capture", "dump notes after an event"],
  ["/inbox", "2", "Memory Inbox", "you approve what's learned"],
  ["/", "3", "Relationship Graph", "the living network map"],
  ["/suggestions", "4", "Intro Queue", "evidence-backed intros"],
  ["/report", "5", "Impact Report", "proof for sponsors & boards"],
];

export default function Nav() {
  const path = usePathname();
  const norm = (p: string) => (p.endsWith("/") && p !== "/" ? p.slice(0, -1) : p);
  return (
    <>
      <nav className="nav">
        {LINKS.map(([href, num, label, desc]) => (
          <Link key={href} href={href} className={norm(path) === href ? "active" : ""}>
            <span className="num">{num}</span>
            <span>{label}<small>{desc}</small></span>
          </Link>
        ))}
      </nav>
      <div className="loop-note">
        <b>The loop:</b> capture a conversation → approve what the AI extracted →
        watch the graph grow → approve introductions → hand over the impact report.
        The AI does the remembering; <b>you</b> make every connection.
      </div>
    </>
  );
}
