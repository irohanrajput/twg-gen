const BULLET = /^\s*[-*•]\s+/;

function withBold(line) {
  return line.split("**").map((part, index) => {
    const isBold = index % 2 === 1;
    return isBold ? <strong key={index}>{part}</strong> : part;
  });
}

export default function Reply({ text }) {
  const lines = text.split("\n").filter((line) => line.trim());
  return lines.map((line, index) => {
    const isBullet = BULLET.test(line);
    return (
      <p key={index} className={isBullet ? "bullet" : undefined}>
        {withBold(line.replace(BULLET, ""))}
      </p>
    );
  });
}
