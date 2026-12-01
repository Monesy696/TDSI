import java.io.*;
import java.nio.file.*;
import java.util.*;
import org.apache.maven.model.Model;
import org.apache.maven.model.io.xpp3.MavenXpp3Reader;
import org.apache.maven.repository.internal.MavenRepositorySystemUtils;
import org.eclipse.aether.*;
import org.eclipse.aether.artifact.*;
import org.eclipse.aether.collection.*;
import org.eclipse.aether.connector.basic.BasicRepositoryConnectorFactory;
import org.eclipse.aether.graph.*;
import org.eclipse.aether.impl.DefaultServiceLocator;
import org.eclipse.aether.repository.*;
import org.eclipse.aether.spi.connector.RepositoryConnectorFactory;
import org.eclipse.aether.spi.connector.transport.TransporterFactory;
import org.eclipse.aether.transport.file.FileTransporterFactory;
import org.eclipse.aether.util.repository.SimpleArtifactDescriptorPolicy;

class Resolve {
  static void say(DependencyNode n,int depth) {
    Artifact a=n.getArtifact();
    String scope=n.getDependency()==null?"":n.getDependency().getScope();
    System.out.printf("row|%d|%s|%s|%s|%s|%s%n",depth,a.getGroupId(),a.getArtifactId(),a.getExtension(),scope,a.getVersion());
    for (DependencyNode c:n.getChildren()) say(c,depth+1);
  }
  public static void main(String[] args) throws Exception {
    Model model;
    try (Reader r=Files.newBufferedReader(Path.of(args[0]))) {model=new MavenXpp3Reader().read(r);}
    DefaultServiceLocator locator=MavenRepositorySystemUtils.newServiceLocator();
    locator.addService(RepositoryConnectorFactory.class,BasicRepositoryConnectorFactory.class);
    locator.addService(TransporterFactory.class,FileTransporterFactory.class);
    locator.setErrorHandler(new DefaultServiceLocator.ErrorHandler(){
      public void serviceCreationFailed(Class<?> t,Class<?> impl,Throwable e){e.printStackTrace();}
    });
    RepositorySystem sys=Objects.requireNonNull(locator.getService(RepositorySystem.class));
    DefaultRepositorySystemSession session=MavenRepositorySystemUtils.newSession();
    session.setSystemProperties(System.getProperties());
    session.setArtifactDescriptorPolicy(new SimpleArtifactDescriptorPolicy(false,false));
    session.setLocalRepositoryManager(sys.newLocalRepositoryManager(session,new LocalRepository(args[2])));
    RemoteRepository repo=new RemoteRepository.Builder("frozen","default",Path.of(args[1]).toAbsolutePath().toUri().toString())
      .setPolicy(new RepositoryPolicy(true,"never","ignore")).build();
    CollectRequest cr=new CollectRequest();
    cr.setRootArtifact(new DefaultArtifact(model.getGroupId()+":"+model.getArtifactId()+":jar:"+model.getVersion()));
    cr.setRepositories(List.of(repo));
    for (org.apache.maven.model.Dependency d:model.getDependencies()) {
      List<Exclusion> x=new ArrayList<>();
      for (org.apache.maven.model.Exclusion a:d.getExclusions())x.add(new Exclusion(a.getGroupId(),a.getArtifactId(),"*","*"));
      cr.addDependency(new Dependency(new DefaultArtifact(d.getGroupId()+":"+d.getArtifactId()+":jar:"+d.getVersion()),"compile",false,x));
    }
    say(sys.collectDependencies(session,cr).getRoot(),0);
  }
}
