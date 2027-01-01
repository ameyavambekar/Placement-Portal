import Link from "next/link";
import type { ReactNode } from "react";
import type { Role, User } from "@/server/api";
import { signOut } from "@/server/actions";
import { getForRole } from "@/server/session";

/** The frame around a role's home page. Other roles see an explanation instead. */
export async function RoleHome({
  role,
  title,
  children,
}: {
  role: Role;
  title: string;
  children: ReactNode;
}) {
  const user = await getForRole<User>(role, "/home");
  return (
    <section className="panel">
      {user ? (
        <>
          <h1>{title}</h1>
          <p className="hint">Signed in as {user.email}</p>
          {children}
        </>
      ) : (
        <>
          <h1>This page is for another kind of account</h1>
          <p>
            You are signed in, but this page is not for your account.{" "}
            <Link href="/sign-in">Go to your home page</Link>, or sign out and use the
            right account.
          </p>
        </>
      )}
      <form action={signOut}>
        <button type="submit" className="secondary">
          Sign out
        </button>
      </form>
    </section>
  );
}
