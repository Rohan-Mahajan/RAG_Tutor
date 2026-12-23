import { createSerwistRoute } from "@serwist/turbopack";

const handler = createSerwistRoute({
    swSrc: "app/sw.ts",
    useNativeEsbuild: true,
});

export const GET = handler.GET;