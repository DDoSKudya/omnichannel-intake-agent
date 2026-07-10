export function fileExtension(filename: string): string {
  const dot = filename.lastIndexOf(".");
  if (dot < 1 || dot === filename.length - 1) {
    return "FILE";
  }
  return filename.slice(dot + 1).toUpperCase().slice(0, 5);
}
