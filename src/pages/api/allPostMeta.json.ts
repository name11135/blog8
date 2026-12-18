import { getCollection } from "astro:content";
import type { APIRoute } from "astro";

export const prerender = true;

export const GET: APIRoute = async () => {
	const posts = await getCollection("posts", ({ data }) => data.draft !== true);
	const metadata = posts.map(({ id, data }) => ({
		id,
		title: data.title,
		published: data.published.toISOString(),
		publishedDate: data.published.toISOString().slice(0, 10),
		description: data.description,
		category: data.category,
		password: Boolean(data.password),
	}));

	return new Response(JSON.stringify(metadata), {
		headers: {
			"Content-Type": "application/json; charset=utf-8",
		},
	});
};
