import Link from "next/link";

export default function NotFound() {
  return (
    <div className="py-20 text-center">
      <div className="sc">404 · Page Not Found</div>
      <h1 className="mt-2 text-[26px] font-bold text-ink">Resource not found</h1>
      <p className="mt-2 text-[14.5px] text-muted">
        The requested route does not exist in the IESET v3 static platform.
      </p>
      <div className="mt-6 flex justify-center gap-3">
        <Link
          href="/"
          className="rounded border border-accent bg-accent px-4 py-2 text-[13px] font-medium text-white no-underline"
        >
          Return to Overview
        </Link>
        <Link
          href="/scoreboard/"
          className="rounded border border-rule-strong bg-bg px-4 py-2 text-[13px] font-medium text-ink no-underline"
        >
          View Scoreboard
        </Link>
      </div>
    </div>
  );
}
