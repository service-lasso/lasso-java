"""Unmodified Core parser + offline cache fixture, never cold network acquisition."""
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
import tempfile

CORE = '3f0a21ff2256f88c534081d102c259e1cf5163ef'
PROBE = r'''
#[cfg(test)]
mod java9_variant_probe {
    use super::*;
    use serde_json::json;
    use std::{process::{Command,Stdio},time::{Duration,Instant},thread};
    fn run(program:&Path,args:&[&str],cwd:&Path)->String{
        let mut child=Command::new(program).args(args).current_dir(cwd).env_clear().env("PATH","").env("HOME",cwd).stdout(Stdio::piped()).stderr(Stdio::piped()).spawn().unwrap();
        let end=Instant::now()+Duration::from_secs(10);while child.try_wait().unwrap().is_none(){if Instant::now()>=end{child.kill().unwrap();child.wait().unwrap();panic!("probe deadline");}thread::sleep(Duration::from_millis(10));}
        let output=child.wait_with_output().unwrap();assert!(output.status.success());assert!(output.stdout.len()<=65536&&output.stderr.len()<=65536);String::from_utf8([output.stdout,output.stderr].concat()).unwrap()
    }
    #[test]
    fn unmodified_parser_and_offline_cache(){
        let bytes=fs::read(std::env::var("JAVA9_VARIANT").unwrap()).unwrap();let normal=fs::read(std::env::var("JAVA9_NORMAL").unwrap()).unwrap();let pin=std::env::var("JAVA9_PIN").unwrap();assert_eq!(digest(&bytes),pin);
        let temp=tempfile::Builder::new().prefix("java9 native probe ").tempdir().unwrap();let cache=temp.path().join("cache");fs::create_dir(&cache).unwrap();
        let manifest=json!({"id":"@java","version":"17.0.18+8","artifact":{"kind":"archive","source":{"type":"github-release","repo":"service-lasso/lasso-java","tag":"unpublished-java9-fixture"},"platforms":{"linux":{"assetName":"lasso-java-17.0.18+8-linux-rust.tar.gz","archiveType":"tar.gz","command":"./bin/java","args":["--version"],"sha256":pin}}}});
        let selection=resolve(&manifest,&Host::current()).unwrap();let entry=cache.join(digest(&serde_json::to_vec(&selection).unwrap()));let payload=entry.join("payload");fs::create_dir_all(&payload).unwrap();extract(&bytes,"tar.gz",&payload).unwrap();
        let metadata:Value=serde_json::from_slice(&fs::read(payload.join("SERVICE-LASSO-PACKAGE.json")).unwrap()).unwrap();assert_eq!(metadata["artifactVariant"],"rust-link-free-v1");assert_eq!(metadata["linkFree"],true);assert_eq!(metadata["legalFilesMaterialized"],148);
        let files=inventory(&payload).unwrap();let command=payload.join("bin/java");let project=temp.path().join("project with spaces");fs::create_dir(&project).unwrap();assert!(run(&command,&["--version"],&project).contains("17.0.18+8"));
        let classes=std::env::var("JAVA9_CLASSES").unwrap();assert_eq!(run(&command,&["-cp",&classes,"Java9Proof"],&project).trim(),"JAVA9_CAPABILITIES_OK");
        let receipt=Receipt{selection:selection.clone(),sha256:pin,size:bytes.len() as u64,root:payload.clone(),command:command.clone(),args:selection.args.clone(),reused:false,files};fs::write(entry.join("receipt.json"),serde_json::to_vec(&receipt).unwrap()).unwrap();
        let installer=Installer::new(&cache).unwrap();let warm=installer.acquire(&selection,true,true).unwrap();assert!(warm.reused);assert_eq!(warm.command,command);assert!(run(&warm.command,&["--version"],&project).contains("17.0.18+8"));
        fs::write(payload.join("SERVICE-LASSO-PACKAGE.json"),b"changed").unwrap();assert!(installer.acquire(&selection,true,true).is_err());let refused=temp.path().join("normal");fs::create_dir(&refused).unwrap();assert_eq!(extract(&normal,"tar.gz",&refused).unwrap_err().to_string(),"unsupported tar member type");
        println!("JAVA9_NATIVE_PROBE:{}",json!({"ok":true,"coldArchiveParser":true,"warmOfflineCacheFixture":true,"coldNetworkAcquisition":false,"javaProbes":2,"capabilityProgram":true,"emptyPath":true,"tamperRefused":true,"normalLinksRefused":true,"publication":false}));
    }
}
'''


def run(core, pins_path, target, javac):
    assert platform.system() == 'Linux' and platform.machine() == 'x86_64'
    pins = json.loads(pins_path.read_bytes())
    assert pins['scope'] == 'linux-x64-jre17-rust-variant' and pins['publication'] is False
    for role in ('normal', 'variant'):
        path = Path(pins[role]['path'])
        assert path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= 512*1024*1024
        assert hashlib.sha256(path.read_bytes()).hexdigest() == pins[role]['sha256']
    raw = subprocess.check_output(['git', '-C', core, 'archive', CORE, 'rust/catalog', 'src/runtime/operator/remote-service-registration.ts'])
    assert len(raw) <= 16*1024*1024
    with tempfile.TemporaryDirectory(prefix='java9-core-source-') as folder:
        root = Path(folder)
        with tarfile.open(fileobj=io.BytesIO(raw)) as source:
            source.extractall(root, filter='data')
        lib = root/'rust/catalog/src/lib.rs'
        original = lib.read_bytes()
        source_sha = hashlib.sha256(original).hexdigest()
        lib.write_bytes(original + PROBE.encode())
        classes = root/'classes with spaces'
        classes.mkdir()
        source = classes/'Java9Proof.java'
        source.write_text('import java.nio.file.*;import java.security.*;import java.net.*;import java.net.http.*;import com.sun.net.httpserver.*;public class Java9Proof{public static void main(String[]args)throws Exception{if(!System.getProperty("java.version").equals("17.0.18")||!"".equals(System.getenv("PATH")))throw new Exception("runtime");Path file=Path.of("owned-file");Files.writeString(file,"fixture");if(!Files.readString(file).equals("fixture")||!java.util.HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(file))).equals("f16d05ec6b29248d2c61adb1e9263f78e4f7bace1b955014a2d17872cfe4064d"))throw new Exception("filesystem/crypto");Files.delete(file);HttpServer server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);server.createContext("/",exchange->{byte[]body={111,107};exchange.sendResponseHeaders(200,body.length);exchange.getResponseBody().write(body);exchange.close();});server.start();try{HttpURLConnection connection=(HttpURLConnection)URI.create("http://127.0.0.1:"+server.getAddress().getPort()+"/").toURL().openConnection();connection.setConnectTimeout(2000);connection.setReadTimeout(2000);connection.setInstanceFollowRedirects(false);try{if(connection.getResponseCode()!=200||!new String(connection.getInputStream().readAllBytes(),java.nio.charset.StandardCharsets.UTF_8).equals("ok"))throw new Exception("http");}finally{connection.disconnect();}}finally{server.stop(0);}System.out.println("JAVA9_CAPABILITIES_OK");}}')
        assert javac.is_absolute() and javac.is_file()
        subprocess.run([javac,'--release','17','-d',classes,source],check=True,capture_output=True,timeout=30)
        env = dict(os.environ, CARGO_TARGET_DIR=str(target), CARGO_INCREMENTAL='0',
                   CARGO_PROFILE_TEST_DEBUG='0', CARGO_PROFILE_DEV_DEBUG='0',
                   JAVA9_VARIANT=pins['variant']['path'], JAVA9_NORMAL=pins['normal']['path'],
                   JAVA9_PIN=pins['variant']['sha256'], JAVA9_CLASSES=str(classes))
        log = pins_path.parent/'native-core.log'
        with log.open('wb') as output:
            subprocess.run(['cargo','test','--locked','--manifest-path',root/'rust/catalog/Cargo.toml',
                            '--lib','java9_variant_probe::unmodified_parser_and_offline_cache',
                            '--','--exact','--nocapture'],env=env,stdout=output,stderr=subprocess.STDOUT,
                           check=True,timeout=300)
        marker = 'JAVA9_NATIVE_PROBE:'
        rows = [line[len(marker):] for line in log.read_text().splitlines() if line.startswith(marker)]
        assert len(rows) == 1
        result = json.loads(rows[0])
        assert result['ok'] is True and result['coldNetworkAcquisition'] is False
        assert lib.read_bytes() == original + PROBE.encode()
    for role in ('normal', 'variant'):
        assert hashlib.sha256(Path(pins[role]['path']).read_bytes()).hexdigest() == pins[role]['sha256']
    result.update(coreRevision=CORE, unmodifiedCatalogSourceSha256=source_sha,
                  archiveSha256=pins['variant']['sha256'], qualified=False)
    receipt = pins_path.parent/'native-core.json'
    receipt.write_text(json.dumps(result,indent=2)+'\n')
    return result


if __name__ == '__main__':
    assert len(sys.argv) == 5
    print(json.dumps(run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(),
                         Path(sys.argv[3]).resolve(), Path(sys.argv[4]).resolve())))
