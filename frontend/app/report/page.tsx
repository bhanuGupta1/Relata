"use client";
/** Event Impact Report (spec section 6): the proof artifact. */
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import Explain from "../explain";

export default function ReportPage() {
  const [report, setReport] = useState<any>(null);
  const [error, setError] = useState("");

  useEffect(() => { api("/api/reports/impact").then(setReport).catch((e) => setError(String(e))); }, []);

  if (error) return <div className="empty warn">{error}</div>;
  if (!report) return <p className="sub">Building report…</p>;

  const maxTopic = Math.max(1, ...report.top_topics.map((t: any) => t.members));

  return (
    <>
      <h1>Impact Report</h1>
      <p className="sub">The event is now an outcome, not a memory.</p>
      <Explain title="Who is this report for, and why does it close the loop?">
        <p><b>What it does:</b> assembles everything the loop already captured — conversations processed, profiles enriched, introductions suggested and approved, members re-engaged, topics trending — into one view. Zero extra admin: it's a summary over data that already exists because you captured and approved it.</p>
        <p><b>Who it's for:</b> hand it to <b>members</b> ("here's what being in this network did"), <b>sponsors</b> ("here's what the event you backed created"), or a <b>board</b> ("here's the community working"). It turns "we had a good event" into evidence.</p>
        <p><b>Why it's useful:</b> renewals, sponsorships, and follow-on engagements are bought with proof of outcomes. This is that proof, generated as a by-product of running the loop.</p>
      </Explain>
      <div className="row">
        <div className="card stat"><b>{report.conversations_captured}</b><span>conversations captured</span></div>
        <div className="card stat"><b>{report.member_updates.approved}</b><span>member profiles enriched</span></div>
        <div className="card stat"><b>{report.introductions.approved}</b><span>introductions made</span></div>
        <div className="card stat"><b>{report.introductions.suggested}</b><span>intro opportunities found</span></div>
        <div className="card stat"><b>{report.follow_ups.total}</b><span>follow-ups captured</span></div>
        <div className="card stat"><b>{report.members_re_engaged}</b><span>members re-engaged</span></div>
      </div>
      <div className="card">
        <h3 style={{ marginTop: 0 }}>What the network is talking about</h3>
        <p className="kv" style={{ marginTop: -6 }}>Trending topics across captured conversations — this is where your next event theme, content idea, or sponsor pitch comes from.</p>
        <table>
          <thead><tr><th style={{ width: "30%" }}>Topic</th><th>Reach</th><th style={{ width: 90 }}>Members</th></tr></thead>
          <tbody>
            {report.top_topics.map((t: any) => (
              <tr key={t.topic}>
                <td style={{ textTransform: "capitalize" }}>{t.topic}</td>
                <td><div className="bar" style={{ width: `${(t.members / maxTopic) * 100}%` }} /></td>
                <td>{t.members}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
