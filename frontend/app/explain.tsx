"use client";
/** Collapsible "what is this & why it matters" explainer used on every page. */
export default function Explain({ title, children, open }: {
  title: string; children: React.ReactNode; open?: boolean;
}) {
  return (
    <details className="explain" open={open}>
      <summary>{title}</summary>
      <div className="body">{children}</div>
    </details>
  );
}
