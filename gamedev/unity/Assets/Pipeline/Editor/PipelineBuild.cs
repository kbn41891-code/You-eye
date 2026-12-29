using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.Animations;
using UnityEditor.Build.Reporting;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Pipeline.EditorTools
{
    /// <summary>Turns a delivery into prefabs, animation controllers and a scene, and builds the game. Also run by the pipeline without the window.</summary>
    public static class PipelineBuild
    {
        const string Made = "Assets/Pipeline/Generated/", Scene = Made + "Main.unity";

        public static DeliveredAsset[] Delivered()
        {
            var f = AssetRules.Incoming + "assets.json";
            if (!File.Exists(f)) return new DeliveredAsset[0];
            return JsonUtility.FromJson<Delivery>(File.ReadAllText(f)).assets ?? new DeliveredAsset[0];
        }

        [MenuItem("Pipeline/Import delivery")]
        public static void Import()
        {
            Guard(() =>
            {
                Directory.CreateDirectory(Made);
                AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
                var assets = Delivered();
                if (assets.Length == 0) throw new Exception("nothing was delivered: run the 'deliver' step first");
                foreach (var a in assets) MakePrefab(a);
                MakeScene(Catalogue.Parse(File.ReadAllText(AssetRules.Incoming + "catalogue.json")), assets);
                AssetDatabase.SaveAssets();
                Debug.Log($"PIPELINE_OK imported {assets.Length} assets");
            });
        }

        static void MakePrefab(DeliveredAsset a)
        {
            var path = AssetRules.Incoming + a.id + ".fbx";
            AssetDatabase.ImportAsset(path, ImportAssetOptions.ForceUpdate | ImportAssetOptions.ForceSynchronousImport);
            var model = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (!model) throw new Exception($"{a.id}.fbx could not be read");
            var root = new GameObject(a.id);
            try
            {
                var o = (GameObject)PrefabUtility.InstantiatePrefab(model);
                o.transform.SetParent(root.transform, false);
                if (a.kind == "character")
                {
                    var anim = o.GetComponent<Animator>();
                    if (!anim) anim = o.AddComponent<Animator>();
                    anim.runtimeAnimatorController = MakeController(a, path);
                    anim.applyRootMotion = false;
                    var body = root.AddComponent<CharacterController>();
                    body.height = Mathf.Max(1, Bounds(o).size.y);
                    body.radius = .24f;
                    body.center = Vector3.up * (body.height / 2 + body.skinWidth);
                    var motor = root.AddComponent<CharacterMotor>();
                    if (a.walk > 0) motor.walkSpeed = a.walk;
                    if (a.run > 0) motor.runSpeed = a.run;
                }
                else if (a.kind == "environment")
                    foreach (var f in o.GetComponentsInChildren<MeshFilter>()) f.gameObject.AddComponent<MeshCollider>().sharedMesh = f.sharedMesh;
                else
                {
                    var b = Bounds(o);
                    var c = root.AddComponent<BoxCollider>();
                    c.center = b.center;
                    c.size = b.size;
                }
                PrefabUtility.SaveAsPrefabAsset(root, Made + a.id + ".prefab");
            }
            finally { UnityEngine.Object.DestroyImmediate(root); }
        }

        static Bounds Bounds(GameObject o)
        {
            var r = o.GetComponentsInChildren<Renderer>();
            if (r.Length == 0) throw new Exception($"{o.name} has nothing to show");
            var b = r[0].bounds;
            foreach (var x in r) b.Encapsulate(x.bounds);
            return b;
        }

        /// <summary>Standing, walking and running blend by speed. Every other move is a state that plays once and goes back.</summary>
        static AnimatorController MakeController(DeliveredAsset a, string path)
        {
            var clips = AssetDatabase.LoadAllAssetsAtPath(path).OfType<AnimationClip>().Where(c => !c.name.StartsWith("__preview__")).ToArray();
            foreach (var want in a.clips ?? new string[0])
                if (clips.All(c => c.name != want)) throw new Exception($"{a.id} lost its move '{want}' on the way in");
            var ac = AnimatorController.CreateAnimatorControllerAtPath(Made + a.id + ".controller");
            ac.AddParameter("speed", AnimatorControllerParameterType.Float);
            var home = ac.CreateBlendTreeInController("move", out BlendTree tree);
            tree.blendParameter = "speed";
            tree.useAutomaticThresholds = false;
            void Add(string name, float at) { var c = clips.FirstOrDefault(x => x.name == name); if (c) tree.AddChild(c, at); }
            Add("idle", 0);
            Add("walk", a.walk > 0 ? a.walk : 1.4f);
            Add("run", a.run > 0 ? a.run : 3.5f);
            var machine = ac.layers[0].stateMachine;
            machine.defaultState = home;
            foreach (var c in clips.Where(c => !AssetRules.Loops.Contains(c.name)))
            {
                var s = machine.AddState(c.name);
                s.motion = c;
                var back = s.AddTransition(home);
                back.hasExitTime = true;
                back.exitTime = .95f;
                back.duration = .2f;
            }
            return ac;
        }

        static void MakeScene(Catalogue list, DeliveredAsset[] assets)
        {
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(.55f, .60f, .68f);
            RenderSettings.ambientEquatorColor = new Color(.42f, .41f, .40f);
            RenderSettings.ambientGroundColor = new Color(.22f, .20f, .18f);
            var sun = new GameObject("Sun").AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.color = new Color(1, .96f, .88f);
            sun.intensity = 1.1f;
            sun.shadows = LightShadows.Soft;
            sun.transform.rotation = Quaternion.Euler(48, -35, 0);
            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane);
            ground.name = "Ground";
            ground.transform.position = Vector3.down * .101f; // just under any room's own floor
            ground.transform.localScale = Vector3.one * 5;
            var cam = new GameObject("Camera").AddComponent<Camera>();
            cam.gameObject.AddComponent<AudioListener>();
            cam.tag = "MainCamera";
            cam.nearClipPlane = .05f;
            cam.fieldOfView = 55;
            cam.transform.position = new Vector3(0, 1.6f, -6);
            foreach (var i in list.items)
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(Made + i.asset + ".prefab");
                if (!prefab) throw new Exception($"{i.pack}/{i.id}: no prefab for {i.asset}");
                var o = (GameObject)PrefabUtility.InstantiatePrefab(prefab);
                o.name = i.id;
                o.transform.SetPositionAndRotation(new Vector3(i.x, i.y, i.z), Quaternion.Euler(0, i.turn, 0));
                if (i.player) o.AddComponent<PlayerController>().view = cam;
                else if (i.actions != null && i.actions.Length > 0) o.AddComponent<Interactable>().item = i;
            }
            if (!EditorSceneManager.SaveScene(scene, Scene)) throw new Exception("the scene could not be saved");
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(Scene, true) };
        }

        [MenuItem("Pipeline/Build for Android")]
        static void Android() => Make("android", "Builds/game.apk");

        public static void Build() => Guard(() => Make(Arg("-pipelineTarget"), Arg("-pipelineOut")));

        static void Make(string target, string to)
        {
            if (!File.Exists(Scene)) Import();
            BuildTarget t;
            switch (target)
            {
                case "android": t = BuildTarget.Android; break;
                case "windows": t = BuildTarget.StandaloneWindows64; break;
                case "linux": t = BuildTarget.StandaloneLinux64; break;
                case "mac": t = BuildTarget.StandaloneOSX; break;
                default: throw new Exception("unknown target " + target);
            }
            if (t == BuildTarget.Android)
            {
#if UNITY_2021_2_OR_NEWER
                var android = UnityEditor.Build.NamedBuildTarget.Android;
                PlayerSettings.SetApplicationIdentifier(android, "app.youeye.game");
                PlayerSettings.SetScriptingBackend(android, ScriptingImplementation.IL2CPP);
#else
                PlayerSettings.SetApplicationIdentifier(BuildTargetGroup.Android, "app.youeye.game");
                PlayerSettings.SetScriptingBackend(BuildTargetGroup.Android, ScriptingImplementation.IL2CPP);
#endif
                PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
                PlayerSettings.defaultInterfaceOrientation = UIOrientation.LandscapeLeft;
            }
            PlayerSettings.productName = "You-eye";
            Directory.CreateDirectory(Path.GetDirectoryName(to));
            var r = BuildPipeline.BuildPlayer(new BuildPlayerOptions { scenes = new[] { Scene }, target = t, locationPathName = to });
            if (r.summary.result != BuildResult.Succeeded) throw new Exception($"the build ended as {r.summary.result} with {r.summary.totalErrors} errors");
            Debug.Log("PIPELINE_OK built " + to);
        }

        static string Arg(string name)
        {
            var a = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(a, name);
            if (i < 0 || i + 1 >= a.Length) throw new Exception("missing " + name);
            return a[i + 1];
        }

        /// <summary>Without the window, an error must end Unity with a code the pipeline can see.</summary>
        static void Guard(Action work)
        {
            try { work(); }
            catch (Exception e)
            {
                Debug.LogError("PIPELINE_ERROR " + e.Message + "\n" + e.StackTrace);
                if (Application.isBatchMode) EditorApplication.Exit(1); else throw;
            }
        }
    }
}
