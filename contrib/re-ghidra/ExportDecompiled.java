// Exports every function of the current program as decompiled C, plus an
// index.json with sizes and the call graph, for use with ghidra_to_aider.py.
//
// Usage (headless):
//   analyzeHeadless <project_dir> <project_name> -import <binary> \
//       -scriptPath <this_dir> -postScript ExportDecompiled.java <out_dir> [timeout_seconds]
//
//@category RE

import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;

import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;

public class ExportDecompiled extends GhidraScript {

	private static final int DEFAULT_TIMEOUT_SECONDS = 60;

	@Override
	protected void run() throws Exception {
		String[] args = getScriptArgs();
		File outDir = new File(args.length > 0 ? args[0] : "re-out");
		int timeout = args.length > 1 ? Integer.parseInt(args[1]) : DEFAULT_TIMEOUT_SECONDS;

		File funcDir = new File(outDir, "functions");
		if (!funcDir.isDirectory() && !funcDir.mkdirs()) {
			throw new IOException("Cannot create " + funcDir);
		}

		DecompInterface decompiler = new DecompInterface();
		try {
			if (!decompiler.openProgram(currentProgram)) {
				throw new IOException("Decompiler failed to open program: " +
					decompiler.getLastMessage());
			}

			List<String> entries = new ArrayList<>();
			FunctionIterator functions = currentProgram.getFunctionManager().getFunctions(true);
			int done = 0;
			int failed = 0;

			for (Function f : functions) {
				monitor.checkCancelled();

				String addr = f.getEntryPoint().toString();
				String file = null;
				String error = null;
				int lines = 0;

				if (!f.isExternal()) {
					DecompileResults res = decompiler.decompileFunction(f, timeout, monitor);
					if (res.decompileCompleted() && res.getDecompiledFunction() != null) {
						String code = res.getDecompiledFunction().getC();
						file = "functions/" + addr + "_" + safeName(f.getName()) + ".c";
						Files.writeString(new File(outDir, file).toPath(), code,
							StandardCharsets.UTF_8);
						lines = code.split("\n", -1).length;
					}
					else {
						error = res.getErrorMessage();
						failed++;
					}
				}

				entries.add(entryJson(f, addr, file, lines, error));
				done++;
			}

			String json = "{\n  \"program\": " + quote(currentProgram.getName()) +
				",\n  \"language\": " + quote(currentProgram.getLanguageID().toString()) +
				",\n  \"functions\": [\n    " + String.join(",\n    ", entries) + "\n  ]\n}\n";
			Files.writeString(new File(outDir, "index.json").toPath(), json,
				StandardCharsets.UTF_8);

			println("ExportDecompiled: " + done + " functions, " + failed + " failed -> " +
				outDir.getAbsolutePath());
		}
		finally {
			decompiler.dispose();
		}
	}

	private String entryJson(Function f, String addr, String file, int lines, String error) {
		StringBuilder sb = new StringBuilder();
		sb.append("{\"name\": ").append(quote(f.getName()));
		sb.append(", \"address\": ").append(quote(addr));
		sb.append(", \"file\": ").append(file == null ? "null" : quote(file));
		sb.append(", \"lines\": ").append(lines);
		sb.append(", \"thunk\": ").append(f.isThunk());
		sb.append(", \"external\": ").append(f.isExternal());
		sb.append(", \"callees\": ").append(names(f.getCalledFunctions(monitor)));
		sb.append(", \"callers\": ").append(names(f.getCallingFunctions(monitor)));
		if (error != null) {
			sb.append(", \"error\": ").append(quote(error));
		}
		return sb.append("}").toString();
	}

	/** Functions are referenced as "address_name", matching the exported file names. */
	private String names(Set<Function> functions) {
		List<String> out = new ArrayList<>();
		for (Function g : functions) {
			out.add(quote(g.getEntryPoint().toString()));
		}
		return "[" + String.join(", ", out) + "]";
	}

	private static String safeName(String name) {
		String s = name.replaceAll("[^A-Za-z0-9_.-]", "_");
		return s.length() > 80 ? s.substring(0, 80) : s;
	}

	private static String quote(String s) {
		StringBuilder sb = new StringBuilder("\"");
		for (char c : s.toCharArray()) {
			switch (c) {
				case '"' -> sb.append("\\\"");
				case '\\' -> sb.append("\\\\");
				case '\n' -> sb.append("\\n");
				case '\r' -> sb.append("\\r");
				case '\t' -> sb.append("\\t");
				default -> {
					if (c < 0x20) {
						sb.append(String.format("\\u%04x", (int) c));
					}
					else {
						sb.append(c);
					}
				}
			}
		}
		return sb.append('"').toString();
	}
}
