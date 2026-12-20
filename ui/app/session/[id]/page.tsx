import { Suspense } from "react"
import { SessionView } from "@/components/session-view"
import { Skeleton } from "@/components/ui/skeleton"

interface PageProps {
  params: Promise<{ id: string }>
}

async function SessionRoute({ params }: PageProps) {
  const { id } = await params
  return <SessionView id={id} />
}

function SessionPageFallback() {
  return (
    <div className="flex h-full flex-col">
      <div className="flex h-14 items-center gap-3 border-b border-black/[0.055] px-5">
        <Skeleton className="h-5 w-48 rounded" />
      </div>
      <div className="mx-auto w-full max-w-[760px] space-y-6 px-6 py-10">
        <Skeleton className="ml-auto h-16 w-2/3 rounded-2xl" />
        <Skeleton className="h-24 w-3/4 rounded-2xl" />
      </div>
    </div>
  )
}

export default function Page({ params }: PageProps) {
  return (
    <Suspense fallback={<SessionPageFallback />}>
      <SessionRoute params={params} />
    </Suspense>
  )
}
