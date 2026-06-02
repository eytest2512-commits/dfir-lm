import { BackgroundRippleEffect } from "@/components/ui/background-ripple-effect";
import PromptBar from "@/components/PromptBar";

export default function Home() {
  return (
    <main className="relative flex min-h-screen w-full flex-col items-center justify-between overflow-hidden bg-neutral-950">
      {/* Ripple grid — top portion */}
      <div className="relative w-full flex-1">
        <BackgroundRippleEffect rows={10} cols={28} cellSize={56} />

        {/* Centered title over the grid */}
        <div className="relative z-10 flex flex-col items-center justify-center h-full min-h-[60vh] px-4 text-center">
          <h1 className="text-4xl font-bold tracking-tight text-neutral-100 md:text-6xl lg:text-7xl">
            EY-chatAgentX
          </h1>
          <p className="mt-4 max-w-lg text-base text-neutral-500 md:text-lg">
            Upload Windows event logs. Get instant threat intelligence.
          </p>
        </div>
      </div>

      {/* Prompt bar — pinned to bottom */}
      <div className="relative z-20 w-full px-4 pb-8 pt-4">
        <PromptBar />
      </div>
    </main>
  );
}
