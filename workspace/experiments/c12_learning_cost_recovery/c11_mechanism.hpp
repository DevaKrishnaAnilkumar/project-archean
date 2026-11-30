// C11-A calls original C08 model verbatim. C11-B changes only founder and transmission rules.
#define main c08_original_main
#include "../c08_heritable_learning/model.cpp"
#undef main
uint8_t inherit_b(uint8_t gt, RNG rng, double p) {
    return rng.unit()<p ? uint8_t(7-gt) : gt; // 2 <-> 5; sensing invariant
}
void replay_b(const std::vector<Event>& events, const std::vector<uint8_t>& genesis,
            int seed, int index, double mutation_probability, const fs::path& path) {
    std::vector<uint16_t> living(founders);
    std::iota(living.begin(), living.end(), 0);
    auto genotypes = genesis;
    auto parents = stream(seed,passive_parent,0,index);
    auto deaths = stream(seed,passive_death,0,index);
    auto muts = stream(seed,passive_mutation,0,index);
    std::vector<Passive> log;
    log.reserve(events.size());
    for (const auto& e : events) {
        if (living.empty()) throw std::runtime_error("Empty passive replay event");
        if (e.parent == UINT16_MAX) {
            auto at = deaths.index(living.size());
            auto id = living[at];
            log.push_back({id,UINT16_MAX,genotypes[id]});
            living[at] = living.back();
            living.pop_back();
        } else {
            auto parent = living[parents.index(living.size())];
            auto id = static_cast<uint16_t>(genotypes.size());
            auto genotype = inherit_b(genotypes[parent],{muts.next()},mutation_probability);
            genotypes.push_back(genotype);
            living.push_back(id);
            log.push_back({id,parent,genotype});
        }
    }
    save(path,log);
}

void run_b(const fs::path& path, int seed, Setting c, int arm, int fixture=-1) {
    fs::create_directories(path);
    std::vector<uint8_t> genesis(founders);
    for (int i=0; i<founders; ++i) genesis[i]=arm==0 ? 2 : arm==1 ? 5 : i<30 ? 2 : 5;
    shuffle(genesis,stream(seed,founder));
    std::vector<Agent> living;
    living.reserve(capacity);
    for (int i=0; i<founders; ++i) living.push_back({uint16_t(i),genesis[i],384,.5});
    std::vector<Step> actions;
    actions.reserve(periods*capacity);
    std::vector<Event> events;
    std::vector<uint8_t> schedule;
    uint16_t next_id = founders;
    auto maps = stream(seed,mapping);
    const int initial = maps.index(2);
    const double probability = arm==3 && fixture!=0 ? .02 : 0;
    for (int t=0; t<periods; ++t) {
        const int random_map = maps.index(2);
        int m = initial;
        if (c.regime==1) m ^= (t/24)%2;
        if (c.regime==2) m = random_map;
        schedule.push_back(m);
        for (auto& agent : living) {
            Step record = forage(agent,c,seed,t,m,fixture==2 ? 0 : fixture==3 ? 1 : -1);
            actions.push_back(record);
            if (!agent.energy) events.push_back({uint16_t(t),agent.id,UINT16_MAX,agent.gt});
        }
        std::erase_if(living,[](const Agent& agent){ return agent.energy==0; });
        if (fixture==1 || living.size()==capacity) continue;
        std::vector<unsigned> eligible;
        for (unsigned i=0; i<living.size(); ++i)
            if (living[i].energy>=512) eligible.push_back(i);
        shuffle(eligible,stream(seed,reproduction,t));
        for (unsigned i : eligible) {
            if (living.size()==capacity) break;
            Agent& parent = living[i];
            parent.energy -= 208;
            uint8_t gt = inherit_b(parent.gt,stream(seed,mutation,next_id),probability);
            events.push_back({uint16_t(t),next_id,parent.id,gt});
            living.push_back({next_id++,gt,192,.5});
        }
    }
    save(path/"founders.bin",genesis);
    save(path/"mapping.bin",schedule);
    save(path/"actions.bin",actions);
    save(path/"events.bin",events);
    if (arm>=2) for (int i=0; i<replays; ++i)
        replay_b(events,genesis,seed,i,probability,path/("passive"+std::to_string(i)+".bin"));
}

