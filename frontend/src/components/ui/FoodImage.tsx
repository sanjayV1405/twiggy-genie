"use client";

import Image from "next/image";
import { useState } from "react";

export function FoodImage({
  src,
  alt,
  className = "",
  sizes = "(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 33vw",
  priority = false,
}: {
  src: string;
  alt: string;
  className?: string;
  sizes?: string;
  priority?: boolean;
}) {
  const [imgSrc, setImgSrc] = useState(src);
  const [loaded, setLoaded] = useState(false);

  return (
    <div className={`relative overflow-hidden bg-neutral-100 ${className}`}>
      <Image
        src={imgSrc}
        alt={alt}
        fill
        priority={priority}
        sizes={sizes}
        onLoad={() => setLoaded(true)}
        onError={() => {
          if (imgSrc !== "/images/hero-feast.jpg") {
            setImgSrc("/images/hero-feast.jpg");
          }
          setLoaded(true);
        }}
        className={`object-cover transition-all duration-500 ease-spring ${
          loaded ? "opacity-100" : "opacity-0"
        } group-hover:scale-[1.04]`}
      />
    </div>
  );
}
