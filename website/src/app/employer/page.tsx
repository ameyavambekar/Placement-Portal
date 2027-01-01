import type { Metadata } from "next";
import { RoleHome } from "@/components/role-home";

export const metadata: Metadata = { title: "Employer home" };

export default function Page() {
  return (
    <RoleHome role="employer" title="Employer home">
      <p>Your account is ready. Your company profile and jobs will appear here.</p>
    </RoleHome>
  );
}
