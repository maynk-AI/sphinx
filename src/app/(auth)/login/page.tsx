import { signIn, auth } from "@/lib/auth";
import { redirect } from "next/navigation";
import { connection } from "next/server";
import { Suspense } from "react";
import { GitBranch, LockKeyhole, Sparkles } from "lucide-react";
import { BrandMark } from "@/components/brand-mark";

async function LoginContent() {
  await connection();
  const session = await auth();
  if (session?.user?.id) redirect("/dashboard");
  return (
    <main className="relative flex min-h-svh items-center justify-center overflow-hidden bg-background px-5 py-10">
      <div
        className="pointer-events-none absolute left-1/2 top-0 h-[540px] w-[840px] -translate-x-1/2 rounded-full opacity-50"
        style={{
          background:
            "radial-gradient(ellipse, rgba(124,91,210,.13), transparent 68%)",
        }}
      />
      <div className="relative grid w-full max-w-[940px] overflow-hidden rounded-2xl border border-border bg-card shadow-2xl shadow-black/20 md:grid-cols-[1.05fr_.95fr]">
        <section className="relative hidden min-h-[560px] flex-col justify-between overflow-hidden border-r border-border bg-[#111014] p-9 md:flex lg:p-11">
          <div className="absolute bottom-0 right-0 h-80 w-80 translate-x-1/4 translate-y-1/4 rounded-full border border-white/[.05]" />
          <div className="absolute bottom-8 right-8 h-52 w-52 translate-x-1/4 translate-y-1/4 rounded-full border border-white/[.05]" />
          <div className="relative flex items-center gap-3">
            <div className="flex size-9 items-center justify-center rounded-lg border border-white/10 bg-white/[.04]">
              <BrandMark className="size-7 object-contain" priority />
            </div>
            <span className="text-sm font-semibold tracking-[.15em] text-white">
              SPHINX
            </span>
          </div>
          <div className="relative">
            <div className="mb-5 flex size-10 items-center justify-center rounded-xl bg-violet-400/[.1] text-violet-300">
              <Sparkles className="size-5" />
            </div>
            <h1 className="max-w-sm text-[34px] font-semibold leading-[1.15] tracking-[-.04em] text-white">
              Your code has a story. Learn to tell it.
            </h1>
            <p className="mt-4 max-w-sm text-sm leading-6 text-zinc-400">
              Practise explaining your engineering decisions with interviews
              grounded in the repositories you build.
            </p>
            <div className="mt-8 space-y-3 text-xs text-zinc-400">
              <p className="flex items-center gap-2.5">
                <GitBranch className="size-4 text-violet-300" /> Questions
                rooted in your own code
              </p>
              <p className="flex items-center gap-2.5">
                <LockKeyhole className="size-4 text-violet-300" /> Private
                repositories stay private
              </p>
            </div>
          </div>
          <p className="relative text-[10px] text-zinc-600">
            A quieter way to get interview ready.
          </p>
        </section>
        <section className="flex min-h-[520px] flex-col justify-center px-6 py-10 sm:px-10 lg:px-12">
          <div className="mb-8 flex items-center gap-3 md:hidden">
            <div className="flex size-9 items-center justify-center rounded-lg border border-border bg-background">
              <BrandMark className="size-7 object-contain" priority />
            </div>
            <span className="text-sm font-semibold tracking-[.15em]">
              SPHINX
            </span>
          </div>
          <p className="text-xs font-semibold uppercase tracking-[.14em] text-primary">
            WELCOME
          </p>
          <h2 className="mt-3 text-[28px] font-semibold tracking-[-.035em]">
            Sign in to your workspace
          </h2>
          <p className="mt-2 text-sm leading-6 text-muted-foreground">
            Continue with GitHub to connect a repository and start practising.
          </p>
          <form
            action={async () => {
              "use server";
              await signIn("github", { redirectTo: "/dashboard" });
            }}
            className="mt-8"
          >
            <button
              type="submit"
              className="flex h-11 w-full items-center justify-center gap-2.5 rounded-lg bg-primary text-sm font-semibold text-primary-foreground transition hover:brightness-110 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring"
            >
              <GitBranch className="size-4" /> Continue with GitHub
            </button>
          </form>
          <div className="my-7 flex items-center gap-3">
            <div className="h-px flex-1 bg-border" />
            <span className="text-[10px] text-muted-foreground">
              SECURE SIGN IN
            </span>
            <div className="h-px flex-1 bg-border" />
          </div>
          <p className="text-center text-[11px] leading-5 text-muted-foreground">
            You’ll be asked to authorize SPHINX to access repositories you
            choose to share through the GitHub App.
          </p>
        </section>
      </div>
    </main>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={<main className="min-h-svh bg-background" />}>
      <LoginContent />
    </Suspense>
  );
}
