include(joinpath(@__DIR__,"../case_c_overlay/screen.jl"))

function class_post(post,clearing,target,horizon)
    _,trace = advance(post,clearing,horizon,.2)
    times = collect(0.:.2:horizon)
    states = [zeros(length(clearing)) for _ in times]
    states[1] = clearing
    for i in axes(trace,2)
        states[i+1][ANGLES] = trace[1:4,i]
        states[i+1][FREQS] = trace[5:8,i]
    end
    machines = classify(times,states,post,target)
    machines
end

function main()
    jobs_file, output_file, horizon_string = ARGS
    horizon = parse(Float64,horizon_string)
    case_rows = readdlm(joinpath(REPO,"inputs/cases.csv"),',',String)
    row = only([Dict(case_rows[1,:].=>r) for r in eachrow(case_rows[2:end,:]) if r[1]=="C"])
    config = load_config(joinpath(REPO,"inputs",row["config"]),row)
    initial = vec(readdlm(joinpath(REPO,"results/C/pre_root.csv"),',',Float64))
    target = vec(readdlm(joinpath(REPO,"results/C/post_root.csv"),',',Float64))
    post,pre = [make_stage(config,name) for name in ("post","pre")]
    jobs = readdlm(jobs_file,',',String)
    output_lock = ReentrantLock()
    mkpath(dirname(output_file))
    open(output_file,"w") do io
        println(io,"study,t_s,bus,g_pu,b_pu,early_trip_s,horizon_s,label,theta_clear,df_clear,bus1,bus2,bus3,bus7,mean_turns,min_remote_turns,max_remote_turns,max_tail_df,max_phase_error,max_phase_width")
        flush(io)
        Threads.@threads :greedy for job in eachrow(jobs)
            study_name,t,bus,g,b,trip = job
            t,g,b,trip = parse.(Float64,(t,g,b,trip))
            bus = parse(Int,bus)
            clearing = initial
            if trip>0
                clearing,_ = advance(shunt_stage(pre,bus,g,b),clearing,trip,.0005)
            end
            if t>trip
                stage = shunt_stage(post,bus,g,b)
                clearing,_ = advance(stage,clearing,t-trip,.0005)
            end
            metrics = class_post(post,clearing,target,horizon)
            labels = [m[2] for m in metrics]
            turns = [m[3] for m in metrics[2:4]]
            lock(output_lock) do
                println(io,join((study_name,t,bus,g,b,trip,horizon,aggregate_label(labels),
                    coordinates(clearing,post)...,labels...,sum(turns)/length(turns),
                    minimum(turns),maximum(turns),
                    maximum(m[5] for m in metrics),maximum(m[6] for m in metrics),
                    maximum(m[7] for m in metrics)),","))
                flush(io)
            end
        end
    end
end
main()
