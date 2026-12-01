package org.tdsi.mojo;
import java.nio.file.Files;
import java.security.MessageDigest;
import java.util.*;
import org.apache.maven.artifact.Artifact;
import org.apache.maven.plugin.AbstractMojo;
import org.apache.maven.plugin.MojoExecutionException;
import org.apache.maven.project.MavenProject;
public final class ReportMojo extends AbstractMojo {
    private MavenProject project;
    public void execute() throws MojoExecutionException {
        try {
            List<String> rows=new ArrayList<>();
            for(Artifact a:project.getArtifacts()) {
                if(!"compile".equals(a.getScope())) continue;
                String sum=HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(a.getFile().toPath())));
                rows.add("TDSI_COORD|"+a.getGroupId()+"|"+a.getArtifactId()+"|"+a.getType()+"|"+a.getScope()+"|"+a.getVersion()+"|"+sum);
            }
            Collections.sort(rows);
            for(String row:rows) System.out.println(row);
        } catch(Exception e) {throw new MojoExecutionException("Could not inspect resolved compile artifacts",e);}
    }
}
