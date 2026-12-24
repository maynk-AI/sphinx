import { auth } from "@/lib/auth";
import { redirect } from "next/navigation";
import { connection } from "next/server";
import { Suspense } from "react";

async function HomeContent() {
  await connection();
  const session = await auth();
  redirect(session?.user?.id ? "/dashboard" : "/login");
  return null;
}

export default function Home() {
  return <Suspense fallback={<main className="min-h-svh bg-background" />}><HomeContent /></Suspense>;
}
