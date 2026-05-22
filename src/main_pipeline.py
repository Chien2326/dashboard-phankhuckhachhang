import sys
import os
import re
import glob
import shutil
import subprocess


def _configure_stdio_utf8():
    """Tránh UnicodeEncodeError (cp1252) khi in tiếng Việt/emoji trên Windows."""
    for stream in (sys.stdout, sys.stderr):
        reconf = getattr(stream, "reconfigure", None)
        if callable(reconf):
            try:
                reconf(encoding="utf-8", errors="replace")
            except Exception:
                pass


_configure_stdio_utf8()

_SRC_DIR = os.path.dirname(os.path.abspath(__file__))
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)


def _prepend_to_path(bin_dir):
    if not bin_dir:
        return
    current_path = os.environ.get("PATH", "")
    if bin_dir not in current_path:
        os.environ["PATH"] = bin_dir + os.pathsep + current_path


_SPARK_EXTRA_JAVA_OPTS = (
    "--add-opens=java.base/java.nio=ALL-UNNAMED "
    "--add-opens=java.base/sun.nio.ch=ALL-UNNAMED "
    "--add-opens=java.security/java.security=ALL-UNNAMED "
    "--add-opens=java.base/java.lang=ALL-UNNAMED "
    "--add-opens=java.base/java.util=ALL-UNNAMED "
    "--add-opens=java.base/java.lang.reflect=ALL-UNNAMED "
    "--add-opens=java.base/java.util.concurrent=ALL-UNNAMED "
    "--add-opens=java.base/java.net=ALL-UNNAMED "
    "--add-opens=java.base/java.text=ALL-UNNAMED "
    "--add-opens=java.base/java.sql=ALL-UNNAMED "
    "--add-opens=java.base/javax.security.auth=ALL-UNNAMED"
)


def _java_executable(java_home):
    if not java_home:
        return None
    name = "java.exe" if os.name == "nt" else "java"
    candidate = os.path.join(java_home, "bin", name)
    return candidate if os.path.isfile(candidate) else None


def _java_major_version(java_exe):
    try:
        proc = subprocess.run(
            [java_exe, "-version"],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        text = (proc.stderr or "") + (proc.stdout or "")
        m = re.search(r'version\s+"(\d+)', text)
        if m:
            return int(m.group(1))
        m = re.search(r'version\s+"(\d+)\.(\d+)', text)
        if m:
            major = int(m.group(1))
            return int(m.group(2)) if major == 1 else major
    except Exception:
        return None
    return None


def _unique_java_homes(paths):
    seen = set()
    out = []
    for p in paths:
        if not p:
            continue
        root = os.path.normpath(os.path.realpath(p))
        if root in seen or not os.path.isdir(root):
            continue
        if not _java_executable(root):
            continue
        seen.add(root)
        out.append(root)
    return out


def _discover_java_installations():
    roots = []
    if os.name == "nt":
        for env_key in ("ProgramFiles", "ProgramFiles(x86)"):
            base = os.environ.get(env_key)
            if not base:
                continue
            for sub in (
                os.path.join(base, "Java"),
                os.path.join(base, "Eclipse Adoptium"),
                os.path.join(base, "Microsoft"),
                os.path.join(base, "Amazon Corretto"),
                os.path.join(base, "Zulu"),
            ):
                if not os.path.isdir(sub):
                    continue
                try:
                    for name in os.listdir(sub):
                        roots.append(os.path.join(sub, name))
                except OSError:
                    continue
        la = os.environ.get("LOCALAPPDATA")
        if la:
            roots.extend(glob.glob(os.path.join(la, "Programs", "Eclipse Adoptium", "*")))
        for prefix in filter(
            None,
            {
                os.environ.get("CONDA_PREFIX"),
                getattr(sys, "base_prefix", ""),
                sys.prefix,
            },
        ):
            roots.append(os.path.join(prefix, "Library"))
    else:
        roots.extend(glob.glob("/usr/lib/jvm/*"))
        roots.extend(glob.glob("/usr/java/*"))

    which_java = shutil.which("java")
    if which_java:
        roots.append(os.path.dirname(os.path.dirname(os.path.realpath(which_java))))

    return _unique_java_homes(roots)


def ensure_java_home_compatible():
    """
    Hadoop (qua Spark) trên JDK 24+ có thể văng 'getSubject is not supported'.
    Ưu tiên JDK 17–23; ghi đè JAVA_HOME nếu biến đang trỏ JDK không tương thích.
    """
    explicit = os.environ.get("JAVA_HOME", "").strip()
    candidates = []
    if explicit:
        candidates.append(explicit)
    candidates.extend(_discover_java_installations())

    def compatible_major(home):
        exe = _java_executable(home)
        if not exe:
            return None
        major = _java_major_version(exe)
        if major is None:
            return None
        return major if 17 <= major <= 23 else None

    ranked = []
    for home in _unique_java_homes(candidates):
        maj = compatible_major(home)
        if maj is None:
            continue
        ranked.append((abs(maj - 21), maj, home))
    ranked.sort()

    if ranked:
        chosen = ranked[0][2]
        if explicit and os.path.normpath(os.path.realpath(explicit)) != os.path.normpath(
            os.path.realpath(chosen)
        ):
            bad_maj = None
            if explicit:
                bad_exe = _java_executable(explicit)
                bad_maj = _java_major_version(bad_exe) if bad_exe else None
            msg = (
                f"[INFO] JAVA_HOME khong tuong thich Spark/Hadoop (JDK {bad_maj}); "
                f"dung JDK tai: {chosen}"
            )
            if not explicit or bad_maj is None or bad_maj >= 24:
                print(msg)
        os.environ["JAVA_HOME"] = chosen
        _prepend_to_path(os.path.join(chosen, "bin"))
        return

    if explicit:
        exe = _java_executable(explicit)
        mj = _java_major_version(exe) if exe else None
        print(
            f"[ERROR] JAVA_HOME={explicit} (JDK {mj}) khong tuong thich hoac khong tim thay JDK 17-23.\n"
            "        Cai Temurin JDK 17: https://adoptium.net/ - roi set JAVA_HOME."
        )
    else:
        print(
            "[ERROR] Khong tim thay JDK 17-23. JDK 24+ thuong gay loi getSubject voi Hadoop.\n"
            "        Cai JDK 17 (Temurin), hoac: conda install -c conda-forge openjdk=17"
        )
    sys.exit(1)


def configure_runtime_env():
    """
    Windows/Linux/GitHub Actions:
    - PYSPARK_PYTHON / PYSPARK_DRIVER_PYTHON
    - SPARK_USER / HADOOP_USER_NAME (giảm đụng UGI khi có thể)
    - Kiểm tra JAVA_HOME tương thích được gọi trong run_pipeline()
    """
    if not os.environ.get("PYSPARK_PYTHON"):
        os.environ["PYSPARK_PYTHON"] = sys.executable
    if not os.environ.get("PYSPARK_DRIVER_PYTHON"):
        os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

    user = os.environ.get("USERNAME") or os.environ.get("USER") or "spark"
    os.environ.setdefault("SPARK_USER", user)
    os.environ.setdefault("HADOOP_USER_NAME", user)

    hadoop_home = os.environ.get("HADOOP_HOME", "").strip()
    if hadoop_home:
        _prepend_to_path(os.path.join(hadoop_home, "bin"))
    else:
        print(
            "[INFO] HADOOP_HOME chua set. Tren Windows neu ghi Parquet loi native IO, "
            "cai winutils va set HADOOP_HOME (xem README).",
            flush=True,
        )


configure_runtime_env()

from pyspark.sql import SparkSession

try:
    from ingestion import ingest_data
    from processing import process_data
except ImportError as e:
    print(f"[ERROR] Khong tim thay module trong 'src'. Chi tiet: {e}")
    sys.exit(1)


def run_pipeline():
    ensure_java_home_compatible()

    spark = (
        SparkSession.builder.appName("BigDataProject")
        .config("spark.driver.extraJavaOptions", _SPARK_EXTRA_JAVA_OPTS)
        .config("spark.executor.extraJavaOptions", _SPARK_EXTRA_JAVA_OPTS)
        .config("spark.hadoop.fs.nativeio.set.lastmodified", "false")
        .getOrCreate()
    )

    spark.sparkContext.setLogLevel("ERROR")

    print("\n" + "=" * 40)
    print("      BẮT ĐẦU CHẠY DATA PIPELINE")
    print("=" * 40)

    try:
        print("\n[STEP 1] Đang thực hiện Ingestion...")
        ingest_data(spark)

        print("\n[STEP 2] Đang thực hiện Processing...")
        process_data(spark)

        print("\n" + "=" * 40)
        print("   [OK] TAT CA CAC BUOC DA HOAN TAT!")
        print("=" * 40)

    except Exception as e:
        print(f"\n[ERROR] Pipeline loi: {e}")
        sys.exit(1)
    finally:
        spark.stop()


if __name__ == "__main__":
    run_pipeline()
