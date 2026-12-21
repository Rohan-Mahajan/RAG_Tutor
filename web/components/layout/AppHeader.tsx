import Link from "next/link";

import { SignOutButton } from "@/components/layout/SignOutButton";

type Props = {
  email?: string | null;
};

export function AppHeader({ email }: Props) {
  return (
    <header className="border-b">
      <div className="mx-auto flex w-full max-w-3xl flex-wrap items-center justify-between gap-3 px-4 py-3">
        <div className="flex items-center gap-4">
          <Link href="/" className="text-lg font-semibold tracking-tight">
            NurseDeck
          </Link>
          <Link href="/settings" className="text-sm text-muted-foreground hover:underline">
            Settings
          </Link>
        </div>
        <div className="flex items-center gap-3">
          {email ? <span className="text-xs text-muted-foreground">{email}</span> : null}
          <SignOutButton />
        </div>
      </div>
    </header>
  );
}
