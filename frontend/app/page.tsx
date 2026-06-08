import ChatWidget from "@/components/ChatWidget";

export default function Home() {
  return (
    <main className="min-h-screen px-4 py-8 md:px-8">
      <section className="mx-auto flex max-w-6xl flex-col gap-8 lg:flex-row lg:items-center">
        <div className="flex-1">
          <div className="mb-5 inline-flex rounded-full border border-blue-200 bg-white/70 px-4 py-2 text-sm font-medium text-blue-700 shadow-sm">
            SupportPilot AI • RAG + citations + handoff
          </div>
          <h1 className="max-w-2xl text-4xl font-black tracking-tight text-slate-950 md:text-6xl">
            A lovely, accurate AI support assistant for modern teams.
          </h1>
          <p className="mt-5 max-w-xl text-lg leading-8 text-slate-600">
            Upload your support docs, let customers ask questions, and return grounded answers with confidence scores and source citations.
          </p>
          <div className="mt-8 grid max-w-xl gap-3 sm:grid-cols-3">
            {["Hybrid search", "Human handoff", "Scalable worker"].map((item) => (
              <div key={item} className="rounded-2xl bg-white/70 p-4 text-sm font-semibold text-slate-700 shadow-sm ring-1 ring-slate-200">
                {item}
              </div>
            ))}
          </div>
        </div>
        <div className="flex-1">
          <ChatWidget />
        </div>
      </section>
    </main>
  );
}
