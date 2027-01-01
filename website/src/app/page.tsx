import Link from "next/link";

export default function Page() {
  return (
    <section className="welcome">
      <h1>Jobs for SPPU graduates</h1>
      <p>
        Employers post jobs here for people who have graduated from Savitribai Phule Pune
        University. Create an account to get started.
      </p>
      <div className="actions">
        <Link className="button" href="/register?role=graduate">
          Register as a graduate
        </Link>
        <Link className="button secondary" href="/register?role=employer">
          Register as an employer
        </Link>
      </div>
      <p>
        Already have an account? <Link href="/sign-in">Sign in</Link>
      </p>
    </section>
  );
}
