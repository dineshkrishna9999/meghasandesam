import { earlyCopy, newestFirst } from "../editions";

export async function GET() {
  const [latest] = await newestFirst();
  const early = await earlyCopy(latest);
  return Response.json({
    final: latest.data.built_at.getTime(),
    early: early?.data.built_at.getTime() ?? null,
    date: early?.id ?? latest.id,
  });
}
