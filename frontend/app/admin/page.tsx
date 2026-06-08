import AdminUploader from "@/components/AdminUploader";

export default function AdminPage() {
  return (
    <main className="min-h-screen px-4 py-8 md:px-8">
      <section className="mx-auto max-w-5xl">
        <div className="mb-8">
          <a href="/" className="text-sm font-semibold text-blue-700 hover:text-blue-900">← Back to chat</a>
          <h1 className="mt-4 text-4xl font-black tracking-tight text-slate-950">Knowledge Base Admin</h1>
          <p className="mt-3 max-w-2xl text-slate-600">
            Upload support documents. The worker will extract text, chunk it, create embeddings, and make it searchable for customer chat.
          </p>
        </div>
        <AdminUploader />
      </section>
    </main>
  );
}
