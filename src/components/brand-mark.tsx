import Image from "next/image";

type BrandMarkProps = {
  className?: string;
  priority?: boolean;
};

export function BrandMark({ className, priority = false }: BrandMarkProps) {
  return (
    <Image
      src="/brand/sphinx-symbol.png"
      alt=""
      aria-hidden="true"
      width={1254}
      height={1254}
      priority={priority}
      className={className}
    />
  );
}
